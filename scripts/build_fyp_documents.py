"""Create the FYP I documentation in copies of the supplied university templates."""
from pathlib import Path
from copy import deepcopy
import json, re, zipfile, hashlib, math, sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/fyp-i'; TMP=ROOT/'tmp/artifacts'; FIG=ROOT/'docs/fyp-i/figures'
for d in [OUT,TMP,FIG]:d.mkdir(parents=True,exist_ok=True)
DOWNLOADS=Path.home()/'Downloads'
SUP='Dr. Muhammad Yaseen Khan'; CODE='CS-FYP-1019'; DATE='30 November 2026'
REPOSITORY='https://github.com/hmzv/medisummarize'
TEAM=['Muhammad Humayun Dar - 23K-0795','Muhammad Hamza Siddiqui - 23K-0500','Hassan Jamal - 22K-5157']
TITLE='MediSummarize AI'
ABSTRACT=("MediSummarize AI brings a patient's lab reports, prescriptions, and discharge notes into one workspace. We built it so reviewers can check extracted text and trace draft summary claims back to the original pages. In a small pilot, we used Qwen2.5-7B to compare summaries based on retrieved passages with summaries based on the full record. Using the same output format and citation IDs improved the number of usable responses. Both methods saw the same source text in the follow-up, so the pilot could not establish a benefit from retrieval. In a separate handwriting test, fine-tuned TrOCR achieved a 34.33% character error rate on cropped words. Future use with patient records will require stronger privacy safeguards and clinical validation.")
REFERENCES=[
'[1] P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," Advances in Neural Information Processing Systems, vol. 33, pp. 9459-9474, 2020. https://arxiv.org/abs/2005.11401.',
'[2] E. Alsentzer et al., "Publicly Available Clinical BERT Embeddings," Proceedings of the 2nd Clinical Natural Language Processing Workshop, pp. 72-78, 2019. doi: 10.18653/v1/W19-1909. https://aclanthology.org/W19-1909/.',
'[3] C.-Y. Lin, "ROUGE: A Package for Automatic Evaluation of Summaries," Text Summarization Branches Out, pp. 74-81, 2004. https://aclanthology.org/W04-1013/.',
'[4] MediSummarize AI project team, "FYP I Project Proposal," FAST NUCES Karachi, Fall 2026, supplied project proposal.',
'[5] MediSummarize AI project team, "MediSummarize AI FYP I source code and tests," GitHub. '+REPOSITORY
]
# Requirement, statement, use case, SDS section, verification and implementation status.
FR=[
('FR-001','The system shall register a demonstration account using a unique email and a password of at least 10 characters.','UC-USER-01','5.6','TC-001 / test_auth.py','Implemented'),
('FR-002','The system shall authenticate a registered user and allow the user to end the browser session.','UC-USER-01','5.6','TC-002 / test_auth.py','Implemented'),
('FR-003','The system shall create and list patient records owned by the authenticated account.','UC-USER-02','5.1','TC-003 / test_records.py','Implemented'),
('FR-004','The system shall filter the visible record list by case label and order it by label or creation date.','UC-USER-02','5.5.1','TC-004 / manual UI check','Implemented; browser check pending'),
('FR-005','The system shall accept PDF, PNG, JPEG and UTF-8 text uploads only after server-side content validation.','UC-USER-03','5.3.2','TC-005 / test_documents.py','Implemented'),
('FR-006','The system shall retain each accepted original outside the web root and permit only its owner to download it.','UC-USER-03','5.6','TC-006 / test_documents.py','Implemented'),
('FR-007','The system shall extract text by page and apply OCR to images or PDF pages with insufficient native text.','UC-USER-04','5.4','TC-007 / test_extraction.py','Implemented'),
('FR-008','The system shall show extracted text with page number, extraction method, and available OCR warnings.','UC-USER-04','5.5.1','TC-008 / extraction tests and UI review','Implemented; browser check pending'),
('FR-009','The system shall chunk extracted pages with document and page provenance and index each record independently.','UC-USER-05','5.4','TC-009 / test_chunking.py, test_retrieval.py','Implemented'),
('FR-010','The system shall retrieve passages only after authorizing the requested record for the current user.','UC-USER-05','5.6','TC-010 / test_retrieval.py','Implemented'),
('FR-011','The system shall produce fixed sections for history, findings, medications, allergies, laboratory findings and unresolved information.','UC-USER-05','5.4','TC-011 / test_summaries.py','Kaggle follow-up passed on six of six test cases per method'),
('FR-012','The system shall move claims with no valid source ID into unresolved information and expose valid citations to the reviewer.','UC-USER-06','5.4','TC-012 / test_summaries.py, SummaryReview.test.tsx','Implemented'),
('FR-013','The system shall export text or JSON including sources, provider metadata, disclaimer and mock labeling.','UC-USER-06','5.5.1','TC-013 / export inspection','Implemented; download check pending'),
('FR-014','The system shall invalidate stored summaries after a source upload, re-extraction or deletion.','UC-USER-07','5.6','TC-014 / test_summaries.py lifecycle test','Implemented'),
('FR-015','The system shall run retrieved-context and non-retrieval baseline conditions while quarantining mock scores.','UC-EVAL-01','5.4','TC-015 / test_evaluation.py, test_evaluation_harness.py','Original pilot and follow-up completed'),
('FR-016','The system shall classify uploads by supported file kind and preserve the detected media type.','UC-USER-03','5.1','TC-016 / test_documents.py','Implemented; clinical classification deferred'),
]
NFR=[
('NFR-001','Performance','The client shall end a summary request after 120 seconds and display a recoverable error.','UC-USER-05','5.5.2','TC-017 / timeout inspection','Implemented timeout; latency unvalidated'),
('NFR-002','Performance','Each evaluation condition shall record generation duration and the retrieved condition shall record retrieval duration in milliseconds.','UC-EVAL-01','5.4','TC-018 / evaluation JSON','Implemented'),
('NFR-003','Safety','Every application view and exported summary shall display the research and source-verification disclaimer.','UC-USER-06','5.5.1','TC-019 / disclaimer test and export inspection','Implemented'),
('NFR-004','Safety','All mock summaries shall carry MOCK/TEST OUTPUT and all mock evaluation rows shall have reportable=false.','UC-EVAL-01','5.4','TC-020 / generation and evaluation tests','Verified'),
('NFR-005','Security','Protected requests from a different owner shall return 404 without disclosing record contents.','UC-USER-02','5.6','TC-021 / isolation tests','Verified'),
('NFR-006','Security','Passwords shall persist only as bcrypt hashes and bearer tokens shall never enter application URLs.','UC-USER-01','5.6','TC-022 / auth tests and source inspection','Implemented'),
('NFR-007','Security','Default upload limits shall be 15 MiB per file, 50 pages per PDF and 2 MiB per text file, enforced on the server.','UC-USER-03','5.6','TC-023 / validation tests','Implemented; configurable'),
('NFR-008','Reliability','Unavailable generation shall produce an explicit error without silently substituting mock output.','UC-USER-05','5.4','TC-024 / provider inspection','Implemented; real outage run pending'),
('NFR-009','Usability','Core views shall operate at 375 px and 1280 px viewport widths with visible keyboard focus and labeled fields.','UC-USER-06','5.5.1','TC-025 / browser and keyboard check','Implemented; visual check pending'),
('NFR-010','Maintainability','The project shall document commands for backend tests, frontend tests and a production frontend build.','UC-EVAL-01','7','TC-026 / verification record','Verified'),
('NFR-011','Portability','The prototype shall support SQLite locally and retain a configurable PostgreSQL connection.','UC-EVAL-01','3.3','TC-027 / configuration tests','SQLite verified; PostgreSQL pending'),
('NFR-012','Reliability','The UI shall retain only unsuccessful files after a partial batch upload so retries do not duplicate successful files.','UC-USER-03','5.5.1','TC-028 / RecordDetailPage.test.tsx','Verified'),
]
STACK=[['Interface','React 19, TypeScript 5, Vite 7, Tailwind CSS 4','Typed browser interface and responsive styles'],['API','FastAPI, Pydantic, SQLAlchemy, Alembic','Validated routes, ownership and migrations'],['Local data','SQLite and protected local files','Current demonstration configuration'],['Intended data','PostgreSQL 16 or newer','Multi-user deployment remains unverified'],['Extraction','PyMuPDF, Pillow, Tesseract','Native text, image validation and OCR'],['Retrieval','hashed-token-v1, NumPy exact cosine','Current lexical baseline without model download'],['Generation','mock-test-v1; local-model adapter','Mock demo and offline Kaggle pilot']]
RISKS=[['Unsupported output','High','High','Validate structure and sources; require manual review.'],['OCR noise or lost negation','Medium','High','Compare OCR warnings with original pages.'],['No model or GPU','High','High','Reserve compute; exclude mock performance claims.'],['Cross-record leakage','Medium','High','Authorize before search and run isolation tests.'],['Clinical-data access','Medium','High','Use sample records in FYP I and obtain approval before working with patient data.'],['Schedule and sign-off','Medium','Medium','Freeze scope and review outstanding evaluation.']]
TEAM_ROWS=[['Muhammad Humayun Dar','23K-0795','Model research and evaluation design'],['Muhammad Hamza Siddiqui','23K-0500','Ingestion, OCR and API/RAG services'],['Hassan Jamal','22K-5157','Authentication, frontend and security checks']]
ABBR=[['API','Application Programming Interface'],['FYP','Final Year Project'],['JWT','JSON Web Token'],['LLM','Large Language Model'],['OCR','Optical Character Recognition'],['RAG','Retrieval-Augmented Generation'],['SDS','Software Design Specification'],['SRS','Software Requirements Specification']]
T=lambda headers,rows:('table',headers,rows)
I=lambda name,caption:('image',name,caption)
B=lambda text:('sub',text)
UCS=[
('UC-USER-01','Manage session','FR-001, FR-002, NFR-006','Reviewer opens registration or login.','A unique email for registration or an existing account for sign-in.','A session opens Records; sign-out clears it.','Enter credentials and submit; validate; return session and open Records.','Invalid or duplicate credentials: display error. Network failure: retry. No account lockout is claimed.'),
('UC-USER-02','Manage records','FR-003, FR-004, NFR-005','Reviewer opens Records.','An authenticated session.','An owned record exists or matching owned records appear.','Enter a record name and create the record. Use search or sorting to find it again.','Blank label: reject. No matches: clear search. Missing or foreign record: 404.'),
('UC-USER-03','Upload and download documents','FR-005, FR-006, FR-016, NFR-007, NFR-012','Reviewer selects or drops files.','An owned record.','Validated sources persist and remain owner-downloadable.','Choose files; validate each file; store metadata and bytes; list documents; request original.','Reject unsupported or oversized files. Partial batch retains failed and unattempted files. Foreign access: 404.'),
('UC-USER-04','Extract and review text','FR-007, FR-008','Reviewer requests extraction or text review.','An accepted source in an owned record.','Pages and warnings are available, or processing reports failure.','Extract native text or apply OCR; preserve metadata; display text for verification.','Missing OCR, unreadable file or empty text: report failure and permit retry with a clearer source.'),
('UC-USER-05','Generate summary','FR-009, FR-010, FR-011, NFR-001, NFR-008','Reviewer chooses Generate summary.','An owned record with extracted or indexed text.','Structured output persists with passages and provider metadata.','Authorize; retrieve section-relevant chunks; build prompt; call provider; validate JSON and sources; display result.','Provider or JSON failure: explicit error. Missing evidence: state unavailable. Mock mode: persistent mock label.'),
('UC-USER-06','Verify and export summary','FR-012, FR-013, NFR-003, NFR-009','Reviewer opens Summary and evidence.','A current stored summary.','Reviewer can locate sources and export the research result.','Choose citation; highlight passage; open source page; compare original; export text or JSON.','Missing source: unavailable error and regenerate. No claim: display unavailable information. Browser download settings may need user action.'),
('UC-USER-07','Remove source or record','FR-014','Reviewer chooses Delete.','Ownership and explicit in-app confirmation.','Resource is removed and stale summaries cannot return.','Confirm; authorize; remove bytes and derived text/chunks; invalidate summary; refresh.','Cancel: no changes. Foreign or missing resource: 404. File-system errors require operator investigation.'),
('UC-EVAL-01','Evaluate prototype','FR-015, NFR-002, NFR-004, NFR-010, NFR-011','Evaluator runs scripts/evaluate.py.','Fixed test cases and a configured generation provider.','JSON and CSV record both conditions and reporting eligibility.','Load fixed splits; chunk; retrieve top four per section; run same provider on both conditions; score; quarantine mock or invalid output.','Provider failure stops run. Image cases use labeled text companions in this harness. Mock execution makes no real-model quality claim.'),
]
TRACE=[list((r[0],r[2],'SDS '+r[3],r[4],r[5],'Must')) for r in FR]+[list((r[0],r[3],'SDS '+r[4],r[5],r[6],'Must')) for r in NFR]
MANIFEST=json.loads((ROOT/'data/synthetic/manifest.json').read_text(encoding='utf-8'))
DATA_ROWS=[[c['id'],c['split'],c['purpose'],', '.join(c['files'])] for c in MANIFEST['cases']]
SRS={
'1.1': ['This specification defines what release 1.0 of MediSummarize AI must do. It follows the FYP I project proposal [4] and gives the team and reviewers a common set of acceptance checks.'],
'1.2':[T(['Audience','Use'],[['Supervisor and committee','Review scope, evidence and acceptance.'],['Project team','Implement, test and maintain requirements.'],['Reviewer / demonstrator','Complete the clinical document review workflow.']])],
'1.3':[T(['Term','Definition'],ABBR)],
'1.4':['FR identifiers name functional requirements. NFR identifiers name measurable quality requirements. UC identifies use cases and TC identifies verification cases. Must means required for FYP I acceptance. Implemented does not imply clinical validation. This specification uses the source template typography and numbering.'],
'2.1':["The proposal starts from a common problem. A patient's history may be spread over different files and visits [4]. The system brings those files together and supplies passages from them to the language model [1]. The current release uses sample records to check the workflow."],
'2.2':['A reviewer needs to see the source of each claim. The app must show when a page could not be read or when the sources lack a detail. It must restrict access to the appropriate account and keep retrieval within the selected patient record.'],
'2.3':['MediSummarize is a standalone web application. Figure 1 shows the reviewer, evaluator, and generation provider. Integration with hospital, pharmacy, or live health record systems lies outside this release.',I('context','Figure 1: System context and external entities')],
'2.4':['After signing in, a reviewer can create a record, add documents, and inspect the extracted text. The app generates a draft with links to supporting passages and can export the result. The evaluation command runs separately from the reviewer workflow.'],
'2.5':['FYP I covers the review app, extraction and retrieval, and an initial evaluation. We completed a real-model pilot and repeated it with consistent source IDs and output formatting. The app supports live generation when a compatible provider is available.','FYP II will compare retrieval methods and expand the evaluation. It also plans role permissions, audit logs, encryption, and deployment tests. Future use with patient data will require approval and validation. Diagnosis, prescribing, and hospital integration fall outside this release.'],
'2.6':['Preserve page references when extracting files (O1). Cite supported claims and mark unavailable details (O2). Reject cross-account access (O3). Compare retrieval with full-text input on the same held-out cases (O4). Document how to run and verify the release (O5). The Kaggle pilot completed the initial O4 comparison.'],
'2.7':[T(['Stakeholder','Interest','Concern'],[['Supervisor','Academic scope and approval','Evidence matches implementation.'],['Project team','Delivery and maintainability','Reproducibility and clear ownership.'],['Academic reviewer','Assess feasibility','No fabricated quality claims.'],['Intended clinician reviewer','Future usability feedback','Source traceability and unsupported claims.']])],
'2.8':[T(['User class','Characteristics','Skill','Functions'],[['Research reviewer','Account holder reviewing patient documents','Basic web skills','Upload, inspect, summarize and export.'],['Evaluator / developer','Runs local services and harness','Technical','Configure provider and collect evidence.']]),'No separate administrator or clinician role exists in FYP I. Account ownership supplies the authorization boundary.'],
'2.9':['Development uses Windows and Python 3.11 or newer with Node.js 22.12 or newer. The browser loads a local React interface; FastAPI serves the API. SQLite supports the current local demo. PostgreSQL is planned but has not been validated here. Tesseract is needed for scan OCR. A real compatible generation server is a separate optional service until configured.'],
'2.10':['The application uses React, TypeScript, and FastAPI. The local setup must work without a cloud API or automatic model download. The operator can configure upload limits. The interface and test documents use English.'],
'2.11':['The review workflow assumes local storage and a person who can verify the draft against its sources. Printed scans use Tesseract, and the optional handwriting path requires the TrOCR checkpoint. Real-model generation requires a compatible inference service.'],
'2.12':[T(['Rule','Required behavior','Source'],[['BR-01','One record represents one patient.','Proposal [4]'],['BR-02','Only the account owner accesses a record and its sources.','Ownership design [5]'],['BR-03','Missing evidence must remain unresolved.','Proposal [4]'],['BR-04','Mock output is excluded from model-quality findings.','Evaluation design [5]']])],
'2.13':['FYP I uses sample records. Before working with patient data, the team must gain the appropriate approval and verify access, storage, and privacy controls. Review dependency and model licenses before distributing them. Supervisor review, signatures, and the similarity check follow the university process.'],
'3.1':['The app has sign-in, registration, a record list, and separate views for documents and summary evidence. System status includes a short review guide. Controls must show keyboard focus and communicate progress and errors. The app asks for confirmation before deletion. See SDS Section 5.5.1.'],
'3.2':['Not applicable: the prototype has no direct sensor, scanner-driver or medical-device interface. Existing files can originate from a scan, but upload uses the browser file picker. Compute capacity for a real model must be assessed separately.'],
'3.3':[T(['Interface','Version / contract','Purpose','Data'],[['FastAPI','/api/v1','Application endpoints','JSON, multipart files, bytes'],['SQLAlchemy','Installed backend dependency','Metadata persistence','Rows and foreign keys'],['Tesseract','Local executable','Image OCR','Images, text and confidence'],['Inference server','Compatible /v1/chat/completions','Real generation when configured','Prompt messages and JSON text']])],
'3.4':['Local development uses HTTP over loopback. The frontend proxy forwards /api to port 8000. Protected requests use bearer tokens in the Authorization header. Uploads use multipart/form-data and other responses use JSON. HTTPS/TLS, production origin configuration and deployment key management belong to FYP II. No email, SMS or WebSocket interface exists.'],
'4.1':['1. Session management: registration, login and sign-out (UC-USER-01). 2. Record organization: create, search, sort and open (UC-USER-02). 3. Sources: validate, upload and download (UC-USER-03), extract and review (UC-USER-04), delete (UC-USER-07). 4. Summarization: retrieve and generate (UC-USER-05), verify and export (UC-USER-06). 5. Evaluation: run both conditions and preserve evidence (UC-EVAL-01).'],
'4.2':['Figure 2 shows the reviewer and evaluator use cases. Provider and OCR interactions are supporting services within the system context.',I('usecases','Figure 2: Prototype use cases')],
'4.3':[],
'4.4':[T(['ID','Requirement','Priority','Use case','Source'],[[r[0],r[1],'Must',r[2],'Proposal [4] / prototype [5]'] for r in FR])],
'5.':['The requirements below define software acceptance targets. The Kaggle pilot tested generation on a fixed set of sample cases.'],
'6.':[T(['Entity','Description','Key attributes'],[['User','Demonstration account','ID, unique email, password hash'],['PatientRecord','Patient record owned by the account','ID, owner, display label'],['Document','Validated original metadata','Kind, checksum, storage name, status'],['ExtractedPage','Page text with provenance','Page, method, warnings, OCR confidence'],['Chunk','Searchable passage','Offsets, source page, embedding model'],['Summary','Generated review snapshot','JSON, evidence, provider, model, mock flag']]),'The local installation keeps files until the owner deletes the source or record. Changing a source invalidates its summaries. To back up a demo, stop the services and copy the database and uploads together. A scheduled retention and backup policy is a requirement for a later deployment.'],
'7.':['The README covers setup, and System includes a short guide to reviewing a record. The API, security, architecture, and evaluation notes accompany the SRS, SDS, and final report.'],
'8.':[T(['Req. ID','Acceptance condition','Verification'],[[r[0],r[1].replace('The system shall','Using a test record, check the system can'),r[4]] for r in FR]),'All Must requirements require passing evidence or an explicitly accepted deviation. The supervisor approves academic scope and final acceptance. The real-model baseline comparison and follow-up are complete. Manual browser rehearsal and sign-off remain open. No approval is implied by generating this document.'],
'9.':[T(['Req. ID','Use case','SDS reference','Test case','Status','Priority'],TRACE)],
'References':REFERENCES,
'Appendices':[B('Appendix A Outstanding acceptance items'),T(['Issue','Owner','Closure condition'],[['Browser and export checks','Hassan Jamal','Verify desktop/mobile views and downloaded artifacts.'],['Deployment and embeddings','Muhammad Hamza Siddiqui','Record selected provider and database configuration.'],['Sign-off and similarity','Project team and supervisor','Complete institutional review and signature process.']])]
}
for uc in UCS:
 SRS['4.3'] += [B(uc[0]+' '+uc[1]),T(['Field','Value'],[['Actor','Evaluator' if uc[0].startswith('UC-EVAL') else 'Research reviewer'],['Priority','Must'],['Trigger',uc[3]],['Preconditions',uc[4]],['Postconditions',uc[5]],['Related requirements',uc[2]]]),B('Main scenario'),uc[6],B('Alternate scenarios and exceptions'),uc[7]]
for sec,cat in [('5.1','Performance'),('5.2','Safety'),('5.3','Security'),('5.4','Reliability'),('5.5','Usability'),('5.6','Maintainability')]:
 chosen=[r for r in NFR if r[1]==cat or (sec=='5.6' and r[1]=='Portability')]
 SRS[sec]=[T(['ID','Requirement','Verification','Priority'],[[r[0],r[2],r[5],'Must'] for r in chosen])]
SDS={
'Document Information':[T(['Field','Value'],[['Customer','FAST NUCES Karachi'],['Project',TITLE+' / '+CODE],['Document','Software Design Specification'],['Document version','1.0'],['Related SRS','1.0'],['Status','FYP I design'],['Authors','; '.join(TEAM)],['Approver',SUP],['Issue date',DATE],['Project repository',REPOSITORY]])],
'Definitions, Acronyms and Abbreviations':[T(['Term','Description'],ABBR)],
'1.1':['This SDS explains how release 1.0 satisfies the companion SRS. Developers use it for implementation, testers derive verification from its interfaces, and reviewers compare design intent with the current source snapshot [5].'],
'1.2':['The intended readers are the project team, reviewers, and future maintainers. The SRS defines the actors, requirements, and release scope.'],
'1.3':['The design separates the browser, authenticated API, document processing, isolated retrieval and generation providers. See SRS Section 2 for product purpose and constraints. The proposal defines the phased delivery boundary [4].'],
'1.4':['This release covers sign-in, extraction, record-specific retrieval, and draft review. It also defines how to connect a language model or an embedding provider. Production access roles, durable jobs, encryption, audit logs, and any model adaptation are planned for the next phase.'],
'1.5':['UML-style component, sequence and state views describe structure and behavior. DFDs distinguish processes, data stores and actors. Entity diagrams show primary/foreign keys and one-to-many relations. Section 6 maps every SRS FR and NFR to a design element and verification case.'],
'2.1':['Design dependencies include SQLAlchemy sessions, Alembic migration head 0007_summary_origin, Tesseract on PATH for OCR, and the compatible generation response contract. Embedding vectors must use the same model identifier and dimension during indexing and querying. The client assumes /api is proxied or configured explicitly.'],
'2.2':['See SRS Sections 2.9 and 2.10. The current design retains a local lexical baseline and avoids automatic neural-model downloads. A record index uses exact cosine search; the implementation does not currently use FAISS or Milvus. Requests and in-process jobs lack distributed coordination, limiting multi-worker operation.'],
'2.3':[T(['Goal','Priority','Design support'],[['Ownership isolation','1','Authorize record before retrieving its index.'],['Source traceability','1','Carry document, page, offsets and citation IDs.'],['Honest research evidence','1','Explicit provider identity and mock quarantine.'],['Maintainability','2','Typed schemas and provider boundaries.'],['Local feasibility','2','SQLite and lexical embeddings without downloads.']])],
'2.4':[T(['Volatile area','Impact','Design mitigation'],[['Generation model','High','Provider interface, fixed schema and explicit errors.'],['Embedding selection','High','Persist model and dimension; reject mismatched index.'],['OCR accuracy','High','Preserve original and warnings; manual verification.'],['Concurrency / deletion','High','Use one local worker for demo; add transactional job/version controls in FYP II.'],['Storage migration','Medium','Database URL and storage paths remain configuration.']])],
'3.1':['Figure 1 partitions the runtime. The reviewer enters through the browser. The API coordinates independently replaceable extraction, retrieval and generation services. Metadata, source bytes and vectors persist in separate stores.',I('architecture','Figure 1: System level component architecture'),T(['Component','Responsibility','Interface'],[['React UI','Session, source and summary review','JSON API / multipart'],['FastAPI routes','Validate request and ownership','Pydantic schemas'],['Ingestion / extraction','Validate, store and extract pages','Document and ExtractedPage'],['Retrieval','Build and search owned indexes','Chunk IDs and evidence text'],['Generation','Call configured provider','Structured JSON text'],['Persistence','Metadata, bytes and vectors','SQLAlchemy and local paths']])],
'3.2':['The API gets the current user and database session before handing requests to the services. Services enforce ownership and coordinate processing. SQLAlchemy manages the metadata, while provider modules wrap the models. The browser accesses files through authorized endpoints.',I('layers','Figure 2: Layered software architecture')],
'3.3':['In the local setup, Vite runs on port 5173 and FastAPI on port 8000. SQLite holds the records. A local inference service can listen on a separate loopback port, commonly 11434. Production TLS, PostgreSQL, and multiple workers need separate testing.',I('deployment','Figure 3: Local deployment and planned inference node')],
'3.4':[T(['Layer','Technology','Version / status','Justification'],[[r[0],r[1],'See lockfile / backend environment',r[2]] for r in STACK])],
'4.':[B('Future extension and reuse'),'GenerationProvider and EmbeddingProvider define replacement points. A SentenceTransformers adapter exists but no neural model has been validated in this environment. React, FastAPI, SQLAlchemy and Tesseract provide existing framework capabilities. Dependency/model licenses require review before redistribution.',B('User interface paradigm'),'A responsive browser workspace uses persistent navigation, a searchable record list and separate document/summary tabs. It exposes loading, empty and failure states. No clinical assessment controls exist.',B('Data management'),'Metadata uses SQLAlchemy. Source bytes use UUID-based local paths outside the web root. Per-record vectors and mappings persist as NumPy and JSON files. Uploaded filenames are display metadata rather than trusted path components.',B('Concurrency and synchronization'),'Transactions protect individual database writes. Record locks protect index updates within one process. Extraction jobs run in that process. Before moving to multiple workers, we need durable jobs and a way to coordinate changes to the same record.',B('Error handling and logging'),'Pydantic checks requests and model responses. AppError carries messages the UI can show, including timeouts and provider failures. A production deployment will need its own durable audit log.'],
'5.1':['SQLAlchemy defines six metadata entities. The schema records ownership and links extracted text back to its document and page. The figures and dictionary below describe those relationships.'],
'5.1.1':[I('er','Figure 4: Entity relationship diagram'), 'A user may own several patient records. Each record holds documents, extracted pages, chunks, and summaries. Pages and chunks point back to their source document. The API uses authorization in addition to UUID lookup.'],
'5.1.2':[],
'5.2':[I('components','Figure 5: Service interfaces and domain components'),T(['Component','Responsibility','Key functions'],[['Auth / records','Identity and owned containers','register_account, login, get_owned_record'],['Ingestion','Validate and protect originals','upload_document, get_owned_document'],['Extraction','Page text and OCR','extract_document, list_extracted_pages'],['Retrieval','Chunk and search','index_owned_record, retrieve_for_record'],['Summarization','Generate and validate citations','generate_record_summary, _parse_and_validate'],['Summary lifecycle','Prevent stale stored snapshots','invalidate_summaries']])],
'5.3':['The following diagrams show how requests and data move through the system. They also show what happens to a source and its summaries as the reviewer uploads, extracts, or deletes it.'],
'5.3.1':[I('context','Figure 6: DFD Level 0 system context'),'The reviewer signs in, uploads documents, and receives the extracted text and summary. The evaluator runs the comparison and receives logs.',I('dfd','Figure 7: DFD Level 1 document and summary processing'),'Processes validate sources, extract pages, index chunks, retrieve text and persist a validated summary. Stores distinguish metadata, source bytes and vector mappings.'],
'5.3.2':[],
'5.3.3':[I('states','Figure 11: Document state transitions'),'An accepted document starts as uploaded. Extraction moves it through processing to extracted or failed. Indexing normally marks it indexed. Deleting a source removes its bytes and derived rows. A new extraction invalidates the saved summary before processing.'],
'5.3.4':[I('activity','Figure 12: Reviewer activity workflow'),'A reviewer checks extracted text, generates a draft, and opens its citations before deciding whether to export. If a step fails, the app gives the reviewer a way to retry or return to the source.'],
'5.4':[B('Extraction and chunking'),'The service reads native PDF text when the page contains at least 40 non-whitespace characters. Otherwise it renders the page at 200 DPI and runs OCR. Printed scans can use Tesseract, and automatic mode can try TrOCR on likely handwritten crops. The chunker keeps text within each page and uses windows of 800 characters with 120 characters of overlap by default.',B('Retrieval'),'The current embedding provider, hashed-token-v1, uses signed token hashing and normalization to produce 256-dimensional vectors. For each of five summary sections, the service runs exact cosine search over the authorized record and keeps up to four hits. Duplicate passages are removed before generation.',B('Generation and validation'),'The prompt asks for fixed JSON sections and treats source passages as data. A compatible provider can receive the response schema and uses the configured token and time limits. Pydantic parses the response. The service removes unknown IDs and sends uncited claims to unresolved information. A reviewer still needs to check whether a valid citation supports the claim.',B('Evaluation'),'The comparison script uses the same chunker and embedding provider as the app. It sends retrieved passages or the full extracted text to the same generator and records context size and runtime. Image cases use prepared transcriptions. ROUGE [3], fact coverage, and citation ID checks describe the pilot. The follow-up gave both conditions the same schema and short IDs. The reportable results exclude mock and malformed outputs.'],
'5.5':['SRS Section 3 defines the external interface requirements. The following views specify navigation, major screens, API contracts and failure messages.'],
'5.5.1':[I('navigation','Figure 13: Navigation between main screens'),I('wireframe','Figure 14: Record review wireframe'),"The wireframe shows the app's main views. After sign-in, Records lets the reviewer create, find, and open a patient record. Each record has a Documents tab and a Summary and evidence tab. Clicking a citation highlights the passage, and Open source page returns to the extracted page. System status includes the review guide. The navigation moves to the top on narrow screens."],
'5.5.2':[T(['Method','Endpoint','Input','Output / errors','Auth'],[['POST','/api/v1/auth/register','email, password','token and user / 422, 409','No'],['POST','/api/v1/auth/login','email, password','token and user / 401','No'],['GET / POST','/api/v1/records','label for POST','owned records / 401','Yes'],['GET / DELETE','/api/v1/records/{r}','record UUID','record or 204 / 404','Yes'],['GET / POST','/api/v1/records/{r}/documents','multipart on POST','document metadata / 400, 413','Yes'],['GET','.../documents/{d}/file','document UUID','original bytes / 404','Yes'],['POST','.../documents/{d}/extract','document UUID','page text / 400, 404','Yes'],['GET','.../documents/{d}/extracted','document UUID','page text / 404','Yes'],['DELETE','.../documents/{d}','document UUID','204 / 404','Yes'],['GET / POST','/api/v1/records/{r}/summary','record UUID','summary / 404, 502, 503, 504','Yes'],['GET','/api/v1/health, /ready, /generation','none','service and provider state','No']])],
'5.6':['The app hashes passwords with bcrypt and keeps JWT bearer tokens in sessionStorage. A script running in the page could read that storage, so the next security design should address that risk. The API checks ownership before reading documents, retrieving passages, or opening summaries. File limits, a CORS allowlist, ignored environment secrets, and storage outside the web root are part of the local setup.','Uploading, deleting, or re-extracting a source invalidates the draft. Deleting a record also removes its associated files. A deployment for patient data will need encrypted storage, production TLS, roles, and an audit log. We also need to test generation while sources change and define retention and deletion procedures.'],
'6.':[T(['SRS requirement','Use case','Design element','Section','Test'],[[r[0],r[2],'Record/processing service or React view',r[3],r[4]] for r in FR]+[[r[0],r[3],'Client/provider/persistence boundary',r[4],r[5]] for r in NFR])],
'7.':['We test the workflow using isolated storage and replaceable providers. The backend suite covers authorization, validation, extraction, indexing, and summary invalidation. The frontend suite checks generation labels, citations, and upload retries. A mock run checks the evaluation pipeline without contributing scores.','The next phase should test concurrent changes, provider failure, semantic retrieval, and the support behind each claim. Deployment checks should cover PostgreSQL, backup recovery, and production access controls. A real-model adversarial test would add evidence beyond what the mock tests can show.'],
'References':REFERENCES,
'Appendices':[B('Appendix A Configuration and reproducibility'),'The README and .env.example list setup and configuration. The GPU guide shows how to use Ollama or open a previously generated summary with its sources. Keep secrets and runtime records outside the submission archive.',B('Appendix B Design limitations'),'Extraction jobs run inside the application process. Large records may outgrow the available context, and lexical hashing can miss related wording. We have yet to complete clinical field normalization and document classification. The summarization study used transcriptions for image cases and did not include independent clinical review.']
}
for fig_no,uc in enumerate([UCS[0],UCS[2],UCS[4]],start=8):
 name={'UC-USER-01':'sequence_login','UC-USER-03':'sequence_upload','UC-USER-05':'sequence_summary'}[uc[0]]
 SDS['5.3.2'] += [I(name,f'Figure {fig_no}: Sequence diagram for {uc[1].lower()}'),uc[6]+' Exceptions: '+uc[7]]
REPORT={
'Acknowledgements':['We acknowledge the guidance of '+SUP+' and the academic review process of FAST NUCES Karachi. We also acknowledge the authors and maintainers of the research and open-source tools cited in this report. This acknowledgement does not imply that a clinician or hospital has validated the prototype.'],
'Abstract':[ABSTRACT,'Keywords: clinical documents, retrieval-augmented generation, source citations, optical character recognition'],
'List of Abbreviations':[T(['Abbreviation','Full form'],ABBR)],
'1.':['We started with a practical question. If a patient brings reports from several visits, how can a reviewer make sense of them without losing track of where each detail came from? MediSummarize brings those files into one record and keeps the original passages within reach while the reviewer reads the draft summary.'],
'1.1':['Laboratory reports, prescriptions and discharge notes can arrive as heterogeneous files. The supplied proposal identifies the burden of reviewing these records and the risk of unsupported model output [4]. Retrieval-augmented generation supplies external passages to a generator [1], motivating a prototype that keeps provenance visible throughout review.'],
'1.2':["A summary can look right while getting a date, a dose, or a negated symptom wrong. We wanted the reviewer to be able to check those details by opening the relevant page. The system also needs to show when information is missing and keep each patient's documents within the right record."],
'1.3':['For FYP I, we set out to read PDFs, images, and text files and preserve their pages for review. The application had to restrict access to the record owner and attach a source to each supported claim. We also wanted to see whether retrieval helped a real model compared with reading the full text. Section 6.2 describes that comparison.'],
'1.4':['In FYP I we built the document review workflow, its requirements and design, and a small evaluation. We used sample records while developing the app. The standard local setup uses a clearly labeled mock generator. We ran the real-model comparison separately and kept model-backed generation available through a configurable provider.','The next phase will test semantic retrieval and model adaptation where feasible, widen the evaluation, and add access roles, audit events, encryption, and deployment controls. Before the system handles patient data, we will need approval and clinical validation. Diagnosis, prescribing, and hospital integration fall outside the current release.'],
'1.5':['Chapter 2 explains the research behind our choices. Chapter 3 describes how we built and tested the prototype. Chapters 4 and 5 summarize the requirements and design. Chapter 6 reports what worked and what still needs testing, followed by the project plan and conclusions.'],
'2.':['We focused the literature review on three decisions in our design. We needed a way to give the model source material, a way to represent passages for retrieval, and a way to evaluate a draft summary. We started with the proposal references and followed the original papers on retrieval-augmented generation, clinical BERT, and ROUGE.'],
'2.1':["Lewis et al. show how a model can use retrieved passages when producing an answer [1]. That gave us a basis for sending passages from the patient's record in the prompt and showing the same passages to the reviewer.", "Alsentzer et al. evaluate BERT representations trained on clinical text [2]. We kept lexical hashing as a baseline because it runs locally with no extra model download. A clinical encoder is a candidate for the next comparison.", "We use ROUGE to measure overlap with a reference summary [3]. We also count expected facts and check that source IDs exist. Opening a citation is the next step for verifying dates, doses, and negation."],
'2.2':[T(['Approach','Method','Strength','Limitation','Project relevance'],[['RAG [1]','Retrieve external passages','Provides explicit context','Task/domain transfer needs testing','Basis for retrieved condition'],['Clinical BERT [2]','Clinical contextual encoder','Domain representation research','Not a full summary workflow','Future encoder comparison'],['ROUGE [3]','Reference overlap','Reproducible comparison','Cannot establish factual support','Automatic metric component'],['MediSummarize AI','Owned sources and evidence review','Inspectable end-to-end prototype','Small evaluation set','Current proof of concept']])],
'2.3':['Our contribution is the review workflow and the way we can test it end to end. A reviewer can start with an uploaded file and follow a draft claim back to the extracted source. The pilot exposed where our approach needs work, including citation formatting and the need for a larger test of retrieval.'],
'3.1':['Figure 1 follows a document through the app. After uploading the source, the reviewer checks the extracted page, generates a draft, and opens the cited passage. Mock mode lets us test these steps locally when a language model is unavailable.',I('pipeline','Figure 1: High level prototype workflow')],
'3.2':['We built the upload and extraction steps first because summary quality depends on the text we can recover. We then tested record isolation and retrieval before adding structured output and the review screens. For the comparison, we recorded the development and held-out splits in the case manifest before running the model.','For each summary section, we retrieved up to four relevant chunks, then removed duplicate passages before sending them to the model. The baseline sent the full extracted record with the same provider and output schema. We recorded context length and runtime. On short records, retrieval often returned nearly every passage, leaving little difference between the inputs.','We used Synthea [8] to generate sample patient records for testing. We built a converter that turns the export into dated visit notes that the app can read. The same process can generate larger batches when needed. We prepared the 30 charts used in the Kaggle comparison separately.'],
'3.3':[T(['Layer / purpose','Technology','Justification'],STACK)],
'3.4':[B('Technical feasibility'),'The review workflow runs locally with Python, Node.js, and SQLite. The lightweight lexical index needs no embedding model download. We ran the real-model pilot on a Kaggle Tesla T4 using a quantized 7B model.',B('Operational feasibility'),'We kept uploads, text review, and source navigation close together so the reviewer could check a claim without leaving the record. We still need clinicians to try the workflow before we can judge how well it fits their work.',B('Economic feasibility'),'The demo runs without a paid API. We have yet to estimate hosting or hardware costs for a deployment. Future experiments should record the resources and model licenses they depend on.'],
'4.':['The companion SRS contains the full requirements. This chapter highlights the behaviors that matter most to the review workflow.'],
'4.1':[T(['ID','Requirement','Priority'],[[r[0],r[1],'Must'] for r in FR if r[0] in {'FR-001','FR-003','FR-005','FR-007','FR-010','FR-011','FR-012','FR-014','FR-015'}])],
'4.2':[T(['ID','Requirement','Category'],[[r[0],r[2],r[1]] for r in NFR if r[0] in {'NFR-002','NFR-003','NFR-004','NFR-005','NFR-007','NFR-009'}])],
'4.3':[I('usecases','Figure 2: Reviewer and evaluator use cases'),'The reviewer uploads documents and checks the resulting draft. The evaluator runs the comparison separately. The prototype has a single user role for document review.'],
'5.':['The companion SDS describes the design in full. Here we explain how the browser, processing services, and data stores work together.'],
'5.1':[I('architecture','Figure 3: Prototype system architecture'),'React sends requests to FastAPI, which checks access before opening a record. SQLite holds metadata, while original files and NumPy indexes live outside the frontend. The app can send a structured generation request to Ollama. We used Qwen2.5-7B in Kaggle, and the local demo can run in mock mode when the provider is unavailable.'],
'5.2':[I('er','Figure 4: Metadata entity relationship diagram'),'The database links each upload to its record and each extracted passage to its document and page. It also stores the user, extracted pages, chunks, and summaries. Migration 0007_summary_origin records whether a summary was generated in the app or imported.'],
'5.3':[I('sequence_summary','Figure 5: Summary request sequence'),"The service checks record ownership, retrieves source passages, and validates the model's JSON before saving the result with its model details. Uploading, deleting, or re-extracting a source invalidates the old summary. The locks used for local updates work within one process."],
'5.4':[I('wireframe','Figure 6: Reviewer interface wireframe'),'The wireframe shows the two main views of a record. Documents holds uploads and extracted text. Summary and evidence shows the draft beside its sources. Selecting a citation highlights the relevant excerpt, and Open source page sends the reviewer back to the matching page. We checked saved citations and inline upload errors at desktop and mobile widths.'],
'6.':['This chapter draws on the repository, automated tests, and the two measured experiments [5]. Mock mode gave us a way to test the app and its citation links. We used real model output when measuring summarization.'],
'6.1':[T(['Module','Current implementation','Verification boundary'],[['Identity and ownership','bcrypt/JWT and owner-scoped APIs','Automated authorization tests'],['Ingestion','PDF, image and text validation/protected files','Content and isolation checks'],['Extraction','Native PDF text, Tesseract, and optional TrOCR','Synthetic extraction tests'],['Retrieval','800/120 character chunks, lexical hashing, exact cosine','Chunking/index/isolation checks'],['Generation','Mock plus compatible adapter; fixed JSON and source validation','Kaggle evaluator ran Qwen2.5-7B'],['Frontend','Record workspace, source/summary tabs, export and guide','Component tests, build, and targeted browser checks'],['Source lifecycle','Invalidate summaries when documents change','Regression test'],['Evaluation','Actual chunk retrieval versus full text','10 of 12 original and 24 of 24 follow-up test outputs passed schema validation.']])],
'6.2':[
 B('Paired summarization pilot'),
 'We ran the comparison on 30 November 2026 using Qwen2.5-7B Instruct in Ollama 0.40.19 on a Kaggle Tesla T4. The Q4_K_M model [6] used temperature 0, an 8,192-token context, and a 1,200-token output limit. We ran retrieval and full-text input on the same six held-out synthetic cases. The three development cases stayed outside the reported scores. For image cases we supplied transcriptions, so this comparison did not measure OCR.',
 T(['Held-out measure','Retrieved passages','Full record text'],[
  ['Summaries that passed schema validation','5 of 6','5 of 6'],
  ['ROUGE-1 F1 (case mean)','0.407','0.437'],
  ['ROUGE-2 F1 (case mean)','0.274','0.258'],
  ['ROUGE-L F1 (case mean)','0.389','0.387'],
  ['Reference-fact coverage (case mean)','73.3%','80.0%'],
  ['Claims with a valid source ID','11 of 11','2 of 14'],
 ]),
 'We calculated quality scores on the five cases that both methods could summarize in the required format. Case F failed because both completions returned strings where the schema expected claim objects. In case C both outputs identified missing allergy and medication information, although the lexical score gave them zero. In case D the retrieval summary missed the lisinopril stop, while the full-text summary introduced a blood-pressure conflict absent from the notes.',
 'The full-text outputs sometimes copied metadata into their references or shortened source IDs. That affected the citation counts, so the original figures capture a difference in formatting as well as citation behavior. The short records also meant that retrieval and full-text input frequently contained much the same material.',
 B('Follow-up on the original cases'),
 'We repeated the experiment with a shared output schema and short source IDs, keeping the model, cases, and decoding settings fixed. Both methods returned valid JSON on all six held-out cases in both follow-up variants. After the format and ID fixes, all 15 scored claims per method cited valid IDs. Adding a timeline instruction reduced mean fact coverage from 83.3% to 77.8% in both methods, although all 10 scored claims per method still had valid IDs.',
 'Both methods captured the lisinopril stop after the format and ID fixes. With the timeline instruction, the full-text answer included its date and the retrieval answer missed the stop. Retrieval selected every available passage in the follow-up, giving both conditions identical prompts. A comparison on longer, unseen records would let us test what happens when retrieval has to choose.',
 'In a separate comparison on 30 charts with 24 dated notes each, both modes produced usable summaries on all 30 charts. Full-chart input matched 58.8% of the reference facts, compared with 45.4% for retrieval. Retrieval used about 42% fewer input characters.',
 B('Handwritten word recognition'),
 'For handwriting, we evaluated all 1,115 official RxHandBD v3 test crops [7]. We selected the fine-tuned checkpoint from epoch 3 using validation results. We reran the pretrained baseline with the published decoder start token so it used the intended decoding settings.',
 T(['OCR system','Character error rate','Exact matches','Digit sequences'],[
  ['Tesseract','78.32%','10 of 1,115','0 of 48'],
  ['Pretrained TrOCR','63.71%','126 of 1,115','13 of 48'],
  ['Fine-tuned TrOCR','34.33%','321 of 1,115','16 of 48'],
 ]),
 "The app can use Tesseract for printed scans and try the trained TrOCR checkpoint on likely handwritten crops. The routing uses the page layout and Tesseract's confidence and can select the wrong engine. The handwriting benchmark covers cropped words. We still need separate tests for full handwritten pages, writer independence, and dose transcription."
],
'6.3':[T(['Test ID','Requirement / feature','Approach','Phase'],[['TC-001/002','Account and session','Backend positive/negative auth tests','FYP I executed'],['TC-005/007','Upload and extraction','Synthetic text/PDF/image cases','FYP I executed'],['TC-009/010','Chunking and isolation','Index and cross-account checks','FYP I executed'],['TC-012/014','Citations and stale snapshots','Citation and lifecycle regression','FYP I executed'],['TC-015/018','Evaluation protocol','Mock dry run then real-model paired run','Paired Kaggle pilot completed'],['TC-025','Usability and responsive behavior','Desktop/mobile, keyboard, upload/export walkthrough','Pending manual verification'],['FYP II extension','Security and deployment','Load, concurrency, backups, roles and TLS','Planned']])],
'7.1':['The original proposal allocates 16 weeks to feasibility and defense preparation [4]. The timeline below preserves that plan as a target sequence rather than fabricated actual completion dates. Source and verification evidence establish current implementation status.',T(['Phase','Original window','Work package','Current status'],[['FYP I','Weeks 1-4','Literature, requirements, proposal','Documentation prepared for review'],['FYP I','Weeks 5-7','Ingestion, OCR and API','Prototype implemented'],['FYP I','Weeks 8-10','Chunking and retrieval','Lexical baseline implemented'],['FYP I','Weeks 11-12','UI and baseline assessment','UI implemented and real-model pilot completed'],['FYP I','Weeks 13-16','Demo, report and defense','Package prepared; supervisor review pending'],['FYP II','Proposed weeks 1-4','Semantic retrieval and real-model benchmark','Planned'],['FYP II','Proposed weeks 5-10','Optional adaptation, roles and audit','Planned'],['FYP II','Proposed weeks 11-16','Full evaluation and hardened deployment','Planned']]),I('timeline','Figure 7: Planned FYP I and FYP II work windows')],
'7.2':[T(['Member','Student ID','Primary responsibility'],TEAM_ROWS),'We shared requirements review, integration, and demo preparation. The table shows the main area each team member took on under the project proposal.'],
'7.3':[T(['Risk','Likelihood','Impact','Mitigation'],RISKS)],
'7.4':['Our next evaluation should use longer records that the model and retrieval configuration have not been tuned on. We want to compare lexical and semantic retrieval and ask independent reviewers whether the evidence supports each claim. We can then judge whether model adaptation is worth testing.','Before a deployment, we need to protect stored files and network traffic, define who can access each record, and record access in an audit log. We also need to test PostgreSQL, backup recovery, and how the app handles overlapping changes to a record.'],
'8.1':['We built a prototype that brings clinical documents together and lets a reviewer trace a draft claim back to its source. The follow-up produced six valid summaries per method, with valid IDs on all 15 scored claims per method after the format and citation fixes. Because the two methods saw identical context, we cannot draw a conclusion about the benefit of retrieval. The separate OCR study showed a clear reduction in character errors on handwritten word crops after fine-tuning.'],
'8.2':['FYP II should evaluate longer records, missing facts, and the effect of OCR errors on summaries. We also need to strengthen security and test the workflow with independent reviewers before considering use with patient data.'],
'References':REFERENCES + [
 '[6] Qwen Team, Qwen2.5 7B Instruct, Apache-2.0 model. https://huggingface.co/Qwen/Qwen2.5-7B-Instruct.',
 '[7] M. M. Islam, RxHandBD, version 3, Mendeley Data. doi: 10.17632/dsb5r6vskg.3.',
 '[8] J. Walonoski et al., "Synthea: An approach, method, and software mechanism for generating synthetic patients and the synthetic electronic health care record," J. Am. Med. Inform. Assoc., vol. 25, no. 3, pp. 230–238, 2018. doi: 10.1093/jamia/ocx079.',
],
'Appendices':[B('Appendix A Synthetic dataset'),T(['Case','Split','Purpose','Upload files'],DATA_ROWS),B('Appendix B Reproduction'),'The README and GPU demo guide explain how to configure live generation and open saved summaries. The Kaggle notebooks and archived results record the inputs, settings, and outputs for each experiment. The Synthea guide records the generator version, seeds, export settings, and steps to reproduce the batch. Review the sampled reference facts before scoring a new cohort.',B('Appendix C Academic review'),"The team still needs to complete supervisor review, signatures, and the university's similarity check."]
}
def font(size=30,bold=False):
 return ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if bold else '')+'.ttf',size)
def lines(draw,text,maxw,f):
 result=[]
 for raw in text.split('\n'):
  current=''
  for word in raw.split():
   if current and draw.textlength(current+' '+word,font=f)>maxw:result.append(current);current=word
   else:current=(current+' '+word).strip()
  result.append(current)
 return result
def text_center(draw,box,text,size=29,bold=False):
 f=font(size,bold); a,b,c,d=box; ls=lines(draw,text,c-a-24,f); lh=size+9;y=(b+d-len(ls)*lh)/2
 for line in ls:
  w=draw.textlength(line,font=f);draw.text(((a+c-w)/2,y),line,font=f,fill='#172a26');y+=lh
def arrow(draw,a,b,label=''):
 draw.line([a,b],fill='#416057',width=3);ang=math.atan2(b[1]-a[1],b[0]-a[0]); l=15
 draw.polygon([b,(b[0]-l*math.cos(ang-.5),b[1]-l*math.sin(ang-.5)),(b[0]-l*math.cos(ang+.5),b[1]-l*math.sin(ang+.5))],fill='#416057')
 if label:
  x=(a[0]+b[0])/2;y=(a[1]+b[1])/2;f=font(23);w=draw.textlength(label,font=f);draw.rectangle((x-w/2-6,y-18,x+w/2+6,y+18),fill='white');draw.text((x-w/2,y-14),label,font=f,fill='#304e44')
def graph(name,nodes,edges,w=1700,h=850):
 im=Image.new('RGB',(w,h),'white');dr=ImageDraw.Draw(im)
 for a,b,label in edges:
  A=nodes[a][1];B_=nodes[b][1]; ac=((A[0]+A[2])/2,(A[1]+A[3])/2);bc=((B_[0]+B_[2])/2,(B_[1]+B_[3])/2)
  if abs(ac[0]-bc[0])>abs(ac[1]-bc[1]):
   start=(A[2] if bc[0]>ac[0] else A[0],ac[1]);end=(B_[0] if bc[0]>ac[0] else B_[2],bc[1])
  else:start=(ac[0],A[3] if bc[1]>ac[1] else A[1]);end=(bc[0],B_[1] if bc[1]>ac[1] else B_[3])
  arrow(dr,start,end,label)
 for key,(text,box,*kind) in nodes.items():
  if kind and kind[0]=='oval':dr.ellipse(box,fill='#f1f6f2',outline='#46665a',width=3)
  else:dr.rectangle(box,fill='#f1f6f2',outline='#46665a',width=3)
  text_center(dr,box,text,30,False)
 im.save(FIG/(name+'.png'))
 (FIG/(name+'.json')).write_text(json.dumps({'nodes':nodes,'edges':edges},indent=2),encoding='utf-8')
def sequence(name,labels,messages):
 w=1700;h=120+len(messages)*105; im=Image.new('RGB',(w,h+80),'white');d=ImageDraw.Draw(im);xs=[130+i*(1440/(len(labels)-1)) for i in range(len(labels))]
 for x,label in zip(xs,labels):
  d.rectangle((x-120,15,x+120,95),fill='#edf3ee',outline='#46665a',width=3);text_center(d,(x-120,15,x+120,95),label,27,True)
  for y in range(110,h,18):d.line((x,y,x,y+9),fill='#82958a',width=2)
 for i,(a,b,label) in enumerate(messages):
  y=160+i*105;arrow(d,(xs[a],y),(xs[b],y));f=font(25);tw=d.textlength(label,font=f);x=(xs[a]+xs[b]-tw)/2;d.rectangle((x-6,y-43,x+tw+6,y-10),fill='white');d.text((x,y-42),label,font=f,fill='#203c30')
 im.save(FIG/(name+'.png'))
 (FIG/(name+'.json')).write_text(json.dumps({'lifelines':labels,'messages':messages},indent=2),encoding='utf-8')
def make_figures():
 graph('pipeline',{'a':('Upload sources',(50,70,500,270)),'b':('Extract / OCR\nPreserve page provenance',(625,70,1075,270)),'c':('Chunk and index\nOwned record only',(1200,70,1650,270)),'d':('Retrieve section passages',(1200,510,1650,710)),'e':('Generate and validate JSON\nMock by default',(625,510,1075,710)),'f':('Reviewer checks citations\nExport research output',(50,510,500,710))},[('a','b',''),('b','c',''),('c','d',''),('d','e',''),('e','f','')])
 graph('context',{'u':('Research reviewer\ncredentials / clinical documents',(40,100,450,330)),'s':('MediSummarize AI\nowned document workflow',(650,100,1090,330)),'g':('Generation provider\nmock or configured LLM',(1280,100,1660,330)),'e':('Evaluator\nrun configuration',(40,580,450,780)),'d':('Local stores\nmetadata / sources / vectors',(650,580,1090,780)),'r':('Evaluation log\nJSON and CSV',(1280,580,1660,780))},[('u','s','request / review'),('s','g','prompt text'),('s','d','owned data'),('e','s','evaluate'),('s','r','results')])
 graph('architecture',{'a':('React browser client\nrecords / sources / evidence',(50,60,500,280)),'b':('FastAPI / Pydantic\nJWT and ownership',(625,60,1075,280)),'c':('Processing services\nvalidate / OCR / retrieve',(1200,60,1650,280)),'d':('SQLAlchemy metadata\nSQLite now, PostgreSQL planned',(50,560,500,790)),'e':('Protected source files\nNumPy record indexes',(625,560,1075,790)),'f':('GenerationProvider\nmock / compatible local server',(1200,560,1650,790))},[('a','b','/api/v1'),('b','c','orchestrate'),('b','d','persist'),('c','e','sources / vectors'),('c','f','passage text')])
 graph('layers',{'a':('Presentation\nReact pages and components',(250,30,1450,165)),'b':('HTTP boundary\nFastAPI routes / auth dependencies / Pydantic',(250,235,1450,370)),'c':('Application services\ningestion / extraction / retrieval / summarization',(250,440,1450,575)),'d':('Persistence and providers\nSQLAlchemy / files / vectors / embeddings / generation',(250,645,1450,800))},[('a','b',''),('b','c',''),('c','d','')])
 graph('deployment',{'a':('Browser\nhttp://localhost:5173',(50,80,500,300)),'b':('Local Vite dev server\n/api proxy to :8000',(625,80,1075,300)),'c':('Local FastAPI process\n127.0.0.1:8000',(1200,80,1650,300)),'d':('Development machine\nSQLite + protected storage',(1200,550,1650,780)),'e':('Optional inference service\n127.0.0.1:11434/v1\nNot currently verified',(625,550,1075,780))},[('a','b','HTTP'),('b','c','HTTP'),('c','d','local I/O'),('c','e','JSON')])
 graph('er',{'u':('users\nPK id\nemail UNIQUE / password_hash',(40,50,500,300)),'r':('patient_records\nPK id / FK owner_id\ndisplay_label',(620,50,1080,300)),'s':('summaries\nPK id / FK owner_id, record_id\nsummary_json / evidence_json\nprovider / model / is_mock',(1200,50,1660,300)),'d':('documents\nPK id / FK owner_id, record_id\nfilename / kind / status',(620,550,1080,800)),'p':('extracted_pages\nPK id / FK document_id\npage / text / method',(40,550,500,800)),'c':('chunks\nPK id / FK document_id\npage / offsets / text',(1200,550,1660,800))},[('u','r','1 to many'),('r','s','1 to many'),('r','d','1 to many'),('d','p','1 to many'),('d','c','1 to many')])
 graph('components',{'a':('Auth / records\nget_owned_record()',(40,60,500,280)),'b':('Ingestion / extraction\nupload_document()\nextract_document()',(620,60,1080,280)),'c':('Retrieval\nindex_owned_record()\nretrieve_for_record()',(1200,60,1660,280)),'d':('Summary lifecycle\ninvalidate_summaries()',(40,560,500,780)),'e':('Summarization\ngenerate_record_summary()\n_parse_and_validate()',(620,560,1080,780)),'f':('Provider interfaces\nembed() / generate()',(1200,560,1660,780))},[('a','b','authorize'),('b','c','index'),('b','d','source change'),('c','e','evidence'),('e','f','generate')])
 graph('dfd',{'a':('Reviewer\nupload / review request',(40,60,480,270)),'b':('P1 Validate and store\nD1 originals + metadata',(630,60,1070,270)),'c':('P2 Extract and chunk\nD2 page and chunk rows',(1220,60,1660,270)),'d':('P3 Embed and retrieve\nD3 record vectors',(1220,560,1660,780)),'e':('P4 Generate and validate\nD4 summary snapshot',(630,560,1070,780)),'f':('Reviewer\nclaim and source review',(40,560,480,780))},[('a','b','files'),('b','c','validated bytes'),('c','d','text chunks'),('d','e','passages'),('e','f','summary + evidence')])
 graph('states',{'a':('uploaded',(50,80,450,240),'oval'),'b':('processing',(650,80,1050,240),'oval'),'c':('extracted',(1250,80,1650,240),'oval'),'d':('indexed',(1250,580,1650,740),'oval'),'e':('failed',(650,580,1050,740),'oval'),'f':('deleted',(50,580,450,740),'oval')},[('a','b','extract'),('b','c','text found'),('c','d','index'),('b','e','failure'),('e','b','retry'),('a','f','delete'),('e','f','delete')])
 graph('activity',{'a':('Create patient record',(50,70,480,240),'oval'),'b':('Upload and validate sources',(630,70,1070,240)),'c':('Extract / inspect text',(1220,70,1650,240)),'d':('Generate summary\nexplicit error on failure',(1220,580,1650,780)),'e':('Check claim and source\nrecord unavailable information',(630,580,1070,780)),'f':('Export labeled research result',(50,580,480,780),'oval')},[('a','b',''),('b','c','accepted'),('c','d','reviewed'),('d','e','valid JSON'),('e','f','review complete')])
 graph('navigation',{'a':('Login / register',(50,70,480,250)),'b':('Records\ncreate / search / sort',(630,70,1070,250)),'c':('Record detail\nDocuments tab',(1220,70,1650,250)),'d':('Summary and evidence\ncitation / source page',(1220,580,1650,780)),'e':('System\nstatus and review guide',(630,580,1070,780)),'f':('Evaluation results',(50,580,480,780))},[('a','b','session'),('b','c','open case'),('c','d','generate'),('b','e','navigation'),('e','f','link')])
 graph('wireframe',{'n':('Navigation\nRecords\nSystem\nSign out',(40,40,365,810)),'h':('Record name                              Generate summary',(410,40,1650,160)),'t':('Add documents      /      Review text      /      Verify summary',(410,205,1650,330)),'s':('Documents tab\nUpload files\nOriginal / Extract / Review',(410,390,985,810)),'e':('Summary and evidence tab\nFixed summary sections\nCitation passage and source page\nExport text / JSON',(1040,390,1650,810))},[])
 sequence('sequence_login',['Reviewer','React','Auth API','Database'],[(0,1,'submit(email, password)'),(1,2,'POST /auth/login'),(2,3,'lookup email / bcrypt verify'),(3,2,'user identity'),(2,1,'JWT + public user'),(1,0,'open owned Records')])
 sequence('sequence_upload',['Reviewer','API','Validation / OCR','Stores'],[(0,1,'POST documents(file)'),(1,2,'check kind / limits'),(2,3,'store protected original + metadata'),(1,2,'extract_document(id)'),(2,3,'pages + chunks + vectors'),(1,0,'metadata / text status')])
 sequence('sequence_summary',['Reviewer','API','Retrieval','Provider / DB'],[(0,1,'POST record summary'),(1,2,'authorize / retrieve(section queries)'),(2,1,'passage text + source IDs'),(1,3,'generate(system, user prompt)'),(3,1,'structured JSON text'),(1,3,'validate IDs / persist snapshot'),(1,0,'summary + evidence + mock flag')])
 # Use-case view uses UML-style ellipses within the system boundary.
 im=Image.new('RGB',(1700,1100),'white');d=ImageDraw.Draw(im);d.rectangle((400,30,1670,1060),outline='#46665a',width=3);d.text((435,50),'MediSummarize AI',font=font(31,True),fill='#172a26')
 d.ellipse((125,340,185,400),outline='#172a26',width=4);d.line((155,400,155,550,100,640),fill='#172a26',width=4);d.line((155,550,210,640),fill='#172a26',width=4);d.line((90,455,220,455),fill='#172a26',width=4);text_center(d,(25,665,325,765),'Research reviewer',28)
 for i,uc in enumerate(UCS):
  col=i%2;row=i//2;box=(460+col*610,140+row*220,1000+col*610,300+row*220);d.ellipse(box,fill='#f1f6f2',outline='#46665a',width=3);text_center(d,box,uc[0]+'\n'+uc[1],27)
  if i<7:d.line((220,455,box[0],(box[1]+box[3])/2),fill='#9baba1',width=2)
 d.text((480,1020),'UC-EVAL-01 actor: evaluator / developer',font=font(25),fill='#324e42');im.save(FIG/'usecases.png')
 # Timeline visual distinguishes proposal work windows from observations.
 im=Image.new('RGB',(1700,880),'white');d=ImageDraw.Draw(im)
 labels=['Planning and requirements','Ingestion and OCR','Retrieval prototype','Frontend and initial assessment','Demo and documentation','FYP II expanded evaluation']
 windows=[(0,1),(1,2),(1,3),(2,4),(3,4),(4,5)]
 for i,txt in enumerate(['I W1-4','I W5-8','I W9-12','I W13-16','II W1-16']):text_center(d,(600+i*210,30,800+i*210,120),txt,26,True)
 for i,(label,(a,b)) in enumerate(zip(labels,windows)):
  y=150+i*105;d.text((25,y+15),label,font=font(29),fill='#172a26')
  for j in range(5):d.rectangle((600+j*210,y,800+j*210,y+65),fill='#e1ebe3' if a<=j<b else '#f8faf8',outline='#9daf9f',width=2)
 d.text((30,815),'Planned windows from proposal; bars do not assert actual completion dates.',font=font(26),fill='#324e42');im.save(FIG/'timeline.png')
def add_paragraph(doc,text,style=None):
 p=doc.add_paragraph(text,style=style)
 p.paragraph_format.widow_control=True
 return p._p
def add_table(doc,headers,rows,prototype):
 # Clone an actual source table, then rebuild its rows while preserving its table properties.
 tbl=deepcopy(prototype)
 for c in list(tbl):
  if c.tag in {qn('w:tr'),qn('w:tblGrid')}:tbl.remove(c)
 grid=OxmlElement('w:tblGrid')
 total=9020; n=len(headers)
 if n==2: widths=[int(total*.29),int(total*.71)]
 elif n==3 and headers[0] in {'ID','Req. ID'}: widths=[1000,6200,1820]
 elif n==4 and headers[0]=='ID':widths=[1100,4600,2220,1100]
 elif n==4:widths=[1700,2200,2320,2800]
 elif n==5 and headers[0]=='ID':widths=[1100,3650,1050,1400,1820]
 elif n==5 and headers[0]=='Column':widths=[2000,1600,900,1700,2820]
 elif n==6:widths=[1100,1250,1000,2300,2300,1070]
 elif n>=5:widths=[1350]+[int((total-1350)/(n-1))]*(n-1)
 else:widths=[int(total/n)]*n
 for width in widths:
  gc=OxmlElement('w:gridCol');gc.set(qn('w:w'),str(width));grid.append(gc)
 tbl.insert(1,grid)
 for ri,row in enumerate([headers]+rows):
  tr=OxmlElement('w:tr');pr=OxmlElement('w:trPr')
  if ri==0:pr.append(OxmlElement('w:tblHeader'))
  # Do not split short matrix rows over page boundaries.
  pr.append(OxmlElement('w:cantSplit'));tr.append(pr)
  for ci,value in enumerate(row):
   tc=OxmlElement('w:tc');tcPr=OxmlElement('w:tcPr');ww=OxmlElement('w:tcW');ww.set(qn('w:w'),str(widths[min(ci,n-1)]));ww.set(qn('w:type'),'dxa');tcPr.append(ww)
   shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E5EBE7' if ri==0 else ('F7F9F7' if ri%2==0 else 'FFFFFF'));tcPr.append(shade)
   tc.append(tcPr);p=OxmlElement('w:p');pp=OxmlElement('w:pPr');spacing=OxmlElement('w:spacing');spacing.set(qn('w:after'),'80');spacing.set(qn('w:before'),'80');spacing.set(qn('w:line'),'240');spacing.set(qn('w:lineRule'),'auto');pp.append(spacing);p.append(pp)
   run=OxmlElement('w:r');rp=OxmlElement('w:rPr');size=OxmlElement('w:sz');size.set(qn('w:val'),'20');rp.append(size)
   if ri==0:rp.append(OxmlElement('w:b'))
   color=OxmlElement('w:color');color.set(qn('w:val'),'000000');rp.append(color);run.append(rp)
   parts=str(value).split('\n')
   for k,part in enumerate(parts):
    if k:run.append(OxmlElement('w:br'))
    tt=OxmlElement('w:t');tt.text=part;run.append(tt)
   p.append(run);tc.append(p);tr.append(tc)
  tbl.append(tr)
 # Use explicit, quiet borders and padding, source-derived geometry.
 pr=tbl.find(qn('w:tblPr'))
 for name in ['tblBorders','tblCellMar','tblW']:
  old=pr.find(qn('w:'+name))
  if old is not None:pr.remove(old)
 borders=OxmlElement('w:tblBorders')
 for side in ['top','left','bottom','right','insideH','insideV']:
  b=OxmlElement('w:'+side);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
 pr.append(borders);m=OxmlElement('w:tblCellMar')
 for side in ['top','left','bottom','right']:
  x=OxmlElement('w:'+side);x.set(qn('w:w'),'90');x.set(qn('w:type'),'dxa');m.append(x)
 pr.append(m);tw=OxmlElement('w:tblW');tw.set(qn('w:w'),str(total));tw.set(qn('w:type'),'dxa');pr.append(tw)
 return tbl
def render_items(doc,items,prototype,captions):
 result=[]
 subject=captions.get('section','Project details')
 for item in items:
  if isinstance(item,str):
   el=add_paragraph(doc,item)
   if captions.get('kind')=='Final_Report':
    from docx.text.paragraph import Paragraph
    p=Paragraph(el,doc._body);p.paragraph_format.line_spacing=1.5;p.paragraph_format.space_after=Pt(6);p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    for r in p.runs:r.font.size=Pt(12)
   result.append(el)
  elif item[0]=='sub':
   subject=item[1]
   p=doc.add_paragraph();r=p.add_run(item[1]);r.bold=True;p.paragraph_format.keep_with_next=True;result.append(p._p)
  elif item[0]=='table':
   table_no=len(captions['tables'])+1; caption=f'Table {table_no}: '+subject;captions['tables'].append(caption)
   p=add_caption(doc,caption,figure=False);result.append(p._p)
   table=add_table(doc,item[1],item[2],prototype)
   if subject in {'Paired summarization pilot','Handwritten word recognition'}:
    for row in table.findall(qn('w:tr'))[:-1]:
     for properties in row.iter(qn('w:pPr')):
      properties.insert(0,OxmlElement('w:keepNext'))
   result.append(table);result.append(add_paragraph(doc,''))
  elif item[0]=='image':
   p=doc.add_paragraph();p.paragraph_format.keep_with_next=True;p.add_run().add_picture(str(FIG/(item[1]+'.png')),width=Inches(6.05));result.append(p._p)
   p=add_caption(doc,item[2],figure=True);captions['figures'].append(item[2]);result.append(p._p)
 return result

def add_caption(doc,text,*,figure):
 p=doc.add_paragraph()
 r=p.add_run(text);r.font.name='Arial';r.font.size=Pt(11);r.italic=True
 p.paragraph_format.space_before=Pt(3 if figure else 6)
 p.paragraph_format.space_after=Pt(8 if figure else 3)
 if figure:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 else:p.paragraph_format.keep_with_next=True
 return p

def key_for(text):
 m=re.match(r'^(\d+(?:\.\d+)*\.?)[ ]+',text)
 if m:
  k=m.group(1);return k if '.' in k.rstrip('.') else k.rstrip('.')+'.'
 return text
def replace_section(doc,heading,items,prototype,captions):
 node=heading._p;following=node.getnext()
 while following is not None and following.tag!=qn('w:sectPr'):
  if following.tag==qn('w:p'):
   sty=following.find('w:pPr/w:pStyle',doc._element.nsmap)
   if sty is not None and (sty.get(qn('w:val'),'').lower().startswith('heading') or sty.get(qn('w:val'),'').lower()=='tocheading'):break
   if ''.join(t.text or '' for t in following.iter(qn('w:t')))=='Table of Contents':break
   # Retain section boundaries and their page-numbering semantics.
   if following.find('w:pPr/w:sectPr',doc._element.nsmap) is not None:break
  nxt=following.getnext();following.getparent().remove(following);following=nxt
 new=render_items(doc,items,prototype,captions);anchor=node
 for el in new:anchor.addnext(el);anchor=el
def set_plain_text(p,text):
 for child in list(p):
  if child.tag!=qn('w:pPr'):p.remove(child)
 # Preserve existing paragraph properties; insert textual values only.
 r=OxmlElement('w:r')
 for i,line in enumerate(text.split('\n')):
  if i:r.append(OxmlElement('w:br'))
  t=OxmlElement('w:t');t.text=line;r.append(t)
 p.append(r)
def fill_front(doc,kind):
 count=0
 for p in doc._element.iter(qn('w:p')):
  text=''.join(p.itertext()) if False else ''.join(t.text or '' for t in p.iter(qn('w:t')))
  if text=='[Student Name]  [Student ID]' or text=='[Student Name – Student ID]':
   replacement=TEAM[count%3];count+=1
  else:
   replacement=text
   pairs={'[TITLE OF YOUR PROJECT]':TITLE,'[Project Title]':TITLE,'[Title of Your Project]':TITLE,'[Title of your project]':TITLE,'[Dr./Mr./Ms. Supervisor Name]':SUP,'[Dr./Mr./Ms. Co-Supervisor Name]':'Not applicable - no co-supervisor','[Project code]':CODE,'[Name or "N/A"]':'Not applicable - no co-supervisor','[Month Year]':'December 2026','[DD Month YYYY]':'2 December 2026','[DD/MM/YYYY]':'09/11/2026','[DD/MM/YY]':'09/11/26','[1.0]':'1.0','[Draft / Reviewed / Approved]':'Prepared for supervisor review','[Supervisor name]':SUP,'[Organization / client]':'FAST NUCES Karachi academic project','[Repository / drive link]':REPOSITORY,'[Names]':'; '.join(TEAM),'[Name]':SUP}
   for a,b in pairs.items():replacement=replacement.replace(a,b)
  if replacement!=text:set_plain_text(p,replacement)
 # Remove instruction and formatting boxes rather than treating them as project content.
 for tbl in list(doc._element.iter(qn('w:tbl'))):
  txt=' '.join(t.text or '' for t in tbl.iter(qn('w:t')))
  if '[Instructions]' in txt or 'Formatting Guidelines (defaults' in txt:
   tbl.getparent().remove(tbl)
 # Drop old TOC caches; they describe the blank template.
 for el in list(doc._element.iter(qn('w:sdt'))):
  txt=' '.join(t.text or '' for t in el.iter(qn('w:instrText')))
  if 'TOC' in txt:el.getparent().remove(el)
 for p in list(doc.paragraphs):
  if p.text.startswith('[Maintain a record') or p.text.startswith('[People to whom') or p.text.startswith('[Once prepared'):
   p._p.getparent().remove(p._p)
 # Set a field-update request without using a LibreOffice save on the template copy.
 settings=doc.settings.element;old=settings.find(qn('w:updateFields'))
 if old is None:old=OxmlElement('w:updateFields');settings.append(old)
 old.set(qn('w:val'),'true')
def add_toc(doc, *, use_template_styles=False):
 for p in doc.paragraphs:
  if p.text.strip()=='Table of Contents':
   anchor=p._p
   headings=[q for q in doc.paragraphs if q.style.name.startswith('Heading') and q.text not in {'Table of Contents','List of Figures','List of Tables'}]
   for i,h in enumerate(headings):
    el=OxmlElement('w:p');pr=OxmlElement('w:pPr');el.append(pr)
    if use_template_styles:
     style=OxmlElement('w:pStyle');style.set(qn('w:val'),'TOC'+h.style.name[-1]);pr.append(style)
     tabs=OxmlElement('w:tabs');tab=OxmlElement('w:tab')
     for name,value in [('val','right'),('leader','dot'),('pos','9016')]:tab.set(qn('w:'+name),value)
     tabs.append(tab);pr.append(tabs)
    spacing=OxmlElement('w:spacing');spacing.set(qn('w:after'),'20');pr.append(spacing)
    if i==0:
     r=OxmlElement('w:r');b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'begin');r.append(b);el.append(r)
     r=OxmlElement('w:r');ins=OxmlElement('w:instrText');ins.text='TOC \\o "1-3" \\h \\z \\u';r.append(ins);el.append(r)
     r=OxmlElement('w:r');b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'separate');r.append(b);el.append(r)
    r=OxmlElement('w:r');t=OxmlElement('w:t');t.text=h.text;r.append(t);el.append(r)
    if i==len(headings)-1:
     r=OxmlElement('w:r');b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'end');r.append(b);el.append(r)
    anchor.addnext(el);anchor=el
   break
def reindex_references(content,headings):
 # IEEE order follows first citation; unused bibliography entries are omitted.
 used=[]
 def scan(x):
  if isinstance(x,str):
   for n in re.findall(r'\[(\d+)\]',x):
    if int(n) not in used:used.append(int(n))
  elif isinstance(x,(tuple,list)):
   for v in x:scan(v)
 for p in headings:
  key=key_for(p.text)
  if key!='References':scan(content.get(key,[]))
 mapping={n:i+1 for i,n in enumerate(used)}
 def remap(x):
  if isinstance(x,str):return re.sub(r'\[(\d+)\]',lambda m:'['+str(mapping.get(int(m.group(1)),int(m.group(1))))+']',x)
  if isinstance(x,list):return [remap(v) for v in x]
  if isinstance(x,tuple):return tuple(remap(v) for v in x)
  return x
 result={k:remap(v) for k,v in content.items()}
 references=content.get('References',REFERENCES)
 result['References']=[re.sub(r'^\[\d+\]',f'[{mapping[n]}]',references[n-1]) for n in used]
 return result
def build(kind,content):
 source=DOWNLOADS/f'FYP-I_{kind}_Template.docx';doc=Document(source)
 original_heads=[p for p in doc.paragraphs if p.style.name.startswith('Heading')]
 content=reindex_references(content,original_heads)
 prototype=deepcopy(doc.tables[-1]._tbl)
 fill_front(doc,kind)
 captions={'figures':[],'tables':[],'kind':kind}
 # Snapshot original heading nodes because new content uses only plain or caption styles.
 for p in original_heads:
  key=key_for(p.text)
  captions['section']=re.sub(r'^\d+(?:\.\d+)*\.?\s+','',p.text)
  if key in content:replace_section(doc,p,content[key],prototype,captions)
 if kind=='Final_Report':
  for p in doc.paragraphs:
   if p.text=='Approval Page':p.paragraph_format.page_break_before=False
 # Build actual figure/table lists after all figures are known.
 for p in doc.paragraphs:
  if p.text=='List of Figures':replace_section(doc,p,captions['figures'],prototype,{'figures':[],'tables':[]})
  if p.text=='List of Tables':replace_section(doc,p,captions['tables'],prototype,{'figures':[],'tables':[]})
 add_toc(doc,use_template_styles=(kind=='Final_Report'))
 # Remove leftover guidance and restore source section geometry exactly.
 for p in list(doc.paragraphs):
  if p.text.strip().startswith('[') and not re.match(r'^\[\d+\]',p.text):
   p._p.getparent().remove(p._p)
 # Front metadata records review state without inventing sign-off.
 for table in doc.tables:
  for row in table.rows:
   vals=[c.text for c in row.cells]
   if vals and vals[0]=='Co-Supervisor' and len(row.cells)>1:row.cells[1].text='Not applicable - no co-supervisor'
 # All source-derived headings remain, including nonapplicable chapters.
 draft=TMP/f'{kind}.docx';doc.save(draft)
 final=OUT/f'MediSummarize_AI_FYP-I_{kind}.docx'
 # Preserve unrelated OOXML parts byte for byte instead of accepting library normalization.
 with zipfile.ZipFile(source) as before,zipfile.ZipFile(draft) as after,zipfile.ZipFile(final,'w',zipfile.ZIP_DEFLATED) as z:
  allowed={'word/document.xml','word/_rels/document.xml.rels','word/settings.xml','[Content_Types].xml'}
  for n in before.namelist():
   data=after.read(n) if n in allowed else before.read(n)
   if re.match(r'word/header\d+\.xml$',n):data=data.replace(b'[Project Title]',b'MediSummarize AI')
   z.writestr(n,data)
  for n in after.namelist():
   if n not in before.namelist():z.writestr(n,after.read(n))
 # Content and preservation checks are separate from visual QA.
 check=Document(final);alltext='\n'.join(p.text for p in check.paragraphs)+'\n'+'\n'.join(c.text for t in check.tables for r in t.rows for c in r.cells)
 leftovers=re.findall(r'\[(?!\d+\])[^\]\n]{1,100}\]',alltext)
 if leftovers:raise ValueError((kind,'Unfilled template slots',leftovers))
 if len(doc.sections)!=len(Document(source).sections):raise ValueError('Section count changed')
 source_headings=[p.text for p in Document(source).paragraphs if p.style.name.startswith('Heading')]
 final_headings=[p.text for p in check.paragraphs if p.style.name.startswith('Heading')]
 if source_headings!=final_headings:raise ValueError((kind,'Heading structure changed'))
 report={'file':str(final),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'sections':len(doc.sections),'headings_preserved':len(final_headings),'figures':len(captions['figures']),'tables':len(check.tables),'unfilled_slots':leftovers}
 (TMP/f'{kind}-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
def dictionary():
 data=json.loads((TMP/'schema.json').read_text())
 for entity,rows in data.items():
  SDS['5.1.2'] += [B(entity),T(['Column','Type / length','Nullable','Default','Key / relation'],rows)]
def main():
 make_figures();dictionary()
 common_history=[T(['Version','Author','Date','Change'],[['1.0','Project team',DATE,'Prepared implementation-aligned documentation for supervisor review.']])]
 for data in [SRS,SDS]:
  data['Document History']=common_history
  data['Document Sign-Off']=[T(['Version','Authority','Signature','Date'],[['1.0',SUP,'','']])]
 SRS['Distribution List']=[T(['Name','Role','Date sent'],[[SUP,'Supervisor','']])]
 build('SRS',SRS);build('SDS',SDS);build('Final_Report',REPORT)
if __name__=='__main__':main()
