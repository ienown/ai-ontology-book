// Run in ai-ontology/ with Node 24 + marked available. No Node dependencies at reading time.
const fs=require('node:fs'), {marked}=require('marked')
const read=p=>fs.readFileSync(p,'utf8').replace(/\r/g,'').trim()
const parse=s=>marked.parse(s,{gfm:true}).replace(/<table>/g,'<div class="scroll"><table>').replace(/<\/table>/g,'</table></div>').replace(/href="https?:[^"]+"/g,a=>a+' target="_blank" rel="noopener"').replace(/href="\.\.\//g,'href="')
const titles=['为什么大模型有时会答错简单问题','从哲学本体论到人工智能','计算机如何理解现实世界','数据库、知识图谱与本体的区别','本体工程的设计方法','RDF、RDFS 与 OWL 入门','SPARQL 查询与 SHACL 校验','如何调研客户和分析企业资料','数据库与 SQL 零基础入门','本体映射与指标语义层','大语言模型与自然语言查询','RAG、知识图谱与智能体','开发收费公路智能问数原型','客户交付、测试与验收']
const pages=titles.map((title,i)=>{
  const f='chapters/'+String(i+1).padStart(2,0)+'.md'
  if(!fs.existsSync(f) && process.argv.includes('--preview'))return {title,lead:'',parts:[],tests:[]}
  const s=read(f), [body,qa]=s.split(/^## 课后练习.*$/m)
  let [intro,...parts]=body.trim().split(/^## /m)
  const [head,...lead]=intro.trim().split('\n')
  title=head.replace(/^#\s*/,'')
  const tests=(qa||'').trim().split(/^### /m).slice(1).map(k=>{
    const [q,...a]=k.trim().split('\n')
    return {q:marked.parseInline(q),a:parse(a.join('\n'))}
  })
  parts=parts.map(t=>{
    const [h,...p]=t.trim().split('\n')
    return {h,html:parse(p.join('\n')).replace(/<p>\s*\{\{LAB\}\}\s*<\/p>/g,'<section class="lab"></section>')}
  })
  console.log(i+1,title,'正文',body.length,'练习',tests.length)
  if(tests.length<6||parts.filter(p=>p.html.includes('class="lab"')).length!==1)throw Error(f+' lab/quiz syntax')
  return {title,lead:parse(lead.join('\n')),parts,tests}
})
let extra={}
for(const [k,file] of Object.entries({refs:'references/guide.md',docs:'customer-data/documents.md',help:'project/README.md',guide:'customer-data/field-guide.md',sql:'labs/sql.md'})){
 if(fs.existsSync(file))extra[k]=parse(read(file))
 else if(!process.argv.includes('--preview')) throw Error(file)
}
fs.writeFileSync('assets/content.js','const chapters='+JSON.stringify(pages)+';\nconst extra='+JSON.stringify(extra)+';\n')
