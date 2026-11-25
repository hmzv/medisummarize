import fs from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root='D:/fyp',build=root+'/tmp/artifacts/slides';
await fs.mkdir(build,{recursive:true});
const p=Presentation.create({slideSize:{width:1280,height:720}});
const data=[
['MediSummarize AI','FYP I implementation and research status',['Secure clinical document summarization using retrieval augmented generation','CS-FYP-1019 · FAST NUCES Karachi · Fall 2026']],
['Problem and project objective','A traceable workflow for fragmented documents',['Bring laboratory reports, prescriptions and discharge notes into one review.','Preserve evidence behind generated claims and state unavailable information.','Research question: does retrieval improve coverage and faithfulness over full-text generation?']],
['FYP I prototype and evaluation','Authenticated document review and two measured experiments',['Upload, extract and review documents in an owned workspace.','The local browser demo labels mock generation. The offline Kaggle runs used real models.','Open System to review the handwriting evaluation results.']],
['Document and review workflow','The reviewer checks the source before accepting a claim',['Add PDFs, scans, or text files to one patient\'s record.','Inspect extracted pages and OCR warnings, then retrieve section-relevant passages.','Generate fixed sections, follow citations, open the source page and export.']],
['Implemented architecture','Local services with replaceable model providers',['React and TypeScript call FastAPI with authenticated record ownership.','SQLite stores metadata. Protected files and NumPy indexes store sources and vectors.','Lexical hashing is the current embedding baseline. Semantic models and PostgreSQL remain unverified.']],
['Frontend review workspace','A focused path from source upload to evidence review',['Create and find patient records. If a batch upload fails, retry the files still in the queue.','Document and summary tabs show sources, extraction states and citations.','Text and JSON exports retain source excerpts, provider metadata and mock labels.']],
['Safety and source lifecycle','A valid source ID still requires human verification',['Authorize before retrieval. Validate source files and reject cross-account access.','Move uncited claims into unresolved information. Show research and mock labels.','Invalidate stored summaries whenever sources change, so stale snapshots cannot return.']],
['Handwriting recognition results','1,115 official RxHandBD v3 test word crops',['Character error rate was 78.32% for Tesseract, 63.71% for pretrained TrOCR and 34.33% after fine-tuning.','Fine-tuned TrOCR read 321 words exactly and matched the digit sequence in 16 of 48 digit-containing crops.','The evaluation covers cropped words. Full pages and dose accuracy need separate testing.']],
['Summarization pilot and follow-up','Qwen2.5-7B reviewed the same six sample cases in each run',['The original pilot produced five valid summaries per method. Both methods reached six after the format and citation fixes.','All 15 scored claims per method had valid source IDs. The timeline instruction reduced fact coverage from 83.3% to 77.8%.','Retrieval selected every passage in the follow-up. Testing retrieval benefit requires longer, unseen records.']],
['Defense demo and FYP II plan','Live generation and saved examples',['When Ollama is available, Generate summary calls Qwen through the app and displays its sources.','If inference is unavailable, open a saved example and identify it as previously generated.','FYP II will test longer records and strengthen privacy controls before work with patient data.']]
];
function txt(s,value,x,y,w,h,size,color='#153d33',bold=false){let a=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=value;a.text.style={fontFamily:'Arial',fontSize:size,bold,color};}
for(let i=0;i<data.length;i++){
 const [title,sub,body]=data[i],s=p.slides.add();s.background.fill=i===0?'#153d33':'#f7f8f1';
 if(i===0){txt(s,title,78,100,1124,100,70,'#ffffff',true);txt(s,sub,82,222,1115,65,31,'#c4ddc7');txt(s,body[0],82,350,1050,100,31,'#ffffff');txt(s,body[1],82,475,1100,45,22,'#c4ddc7');txt(s,'Muhammad Humayun Dar (23K-0795) · Muhammad Hamza Siddiqui (23K-0500)\nHassan Jamal (22K-5157) · Supervisor: Dr. Muhammad Yaseen Khan',82,552,1100,70,20,'#ffffff');}
 else{txt(s,title,78,62,1124,80,44,'#153d33',true);txt(s,sub,80,154,1120,65,27,'#536b57');body.forEach((b,j)=>txt(s,b,80,273+j*118,1100,96,29,'#203f32'));}
 txt(s,String(i+1)+' / '+data.length+'     MediSummarize AI · FYP I · 30 November 2026',80,665,1110,26,15,i===0?'#c4ddc7':'#536b57');
 s.speakerNotes.text='Project CS-FYP-1019. See the final report and output/fyp-i/evaluation for the original Kaggle pilot and follow-up. Both original case F outputs failed schema validation. The revised studies reuse the original cases and run on the same model. Refer to docs/fyp-i/gpu-demo.md for live setup and saved-output provenance.';
 await fs.writeFile(build+'/slide-'+(i+1)+'.png',new Uint8Array(await (await p.export({slide:s,format:'png',scale:1})).arrayBuffer()));
}
await (await PresentationFile.exportPptx(p)).save(build+'/candidate.pptx');
const skill="C:/Users/Hamza's PC/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations";
const {finalizePresentation}=await import(pathToFileURL(skill+'/container_tools/artifact_tool_utils.mjs').href);
await finalizePresentation({workspaceDir:root,candidatePath:build+'/candidate.pptx',finalPath:root+'/output/fyp-i/MediSummarize_AI_FYP-I_Defense_Review.pptx',pythonExecutable:"C:/Users/Hamza's PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe",integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],fontPolicy:{basis:'design',families:['Arial']},verifyArtifactToolImport:true,explicitTotalSlideCount:10,receiptPath:build+'/validation-'+Date.now()+'.json'});
await fs.copyFile(root+'/output/fyp-i/MediSummarize_AI_FYP-I_Defense_Review.pptx',root+'/output/fyp-i/MediSummarize_AI_FYP-I_Defense.pptx');
await fs.unlink(root+'/output/fyp-i/MediSummarize_AI_FYP-I_Defense_Review.pptx');
console.log('Defense PPTX finalized.');
