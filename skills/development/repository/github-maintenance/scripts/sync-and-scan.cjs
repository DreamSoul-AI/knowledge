const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const flags = Object.fromEntries(process.argv.slice(2).filter(x => x.startsWith('--') && x.includes('=')).map(x => { const i=x.indexOf('='); return [x.slice(2,i),x.slice(i+1)]; }));
if (!flags.organization || !flags['repo-root'] || !flags['work-dir']) throw new Error('Required: --organization=OWNER --repo-root=PATH --work-dir=PATH');
const organization = flags.organization;
const snapshotMode = flags.snapshot || 'docs';
if (!['docs','full'].includes(snapshotMode)) throw new Error('snapshot must be docs or full');
const root = path.resolve(flags['work-dir']);
const repoRoot = path.resolve(flags['repo-root']);
const priority = new Set((flags.repos || '').split(',').filter(Boolean));
fs.mkdirSync(root, { recursive: true });
function run(exe, args, cwd = root) {
  return new Promise((resolve, reject) => {
    const child = spawn(exe, args, { cwd, windowsHide: true, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' } });
    let stdout = '', stderr = '';
    const timer = setTimeout(() => child.kill(), 180000);
    child.stdout.on('data', b => stdout += b);
    child.stderr.on('data', b => stderr += b);
    child.on('error', reject);
    child.on('close', code => { clearTimeout(timer); code === 0 ? resolve(stdout.trim()) : reject(new Error(`${exe} ${args.join(' ')} [${code}] ${stderr.slice(-1800)}`)); });
  });
}
function git(repo, args) { return run('git', ['-c', `safe.directory=${repo.replaceAll('\\','/')}`, '-C', repo, ...args]); }
function files(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(e => e.isSymbolicLink() ? [] : e.isDirectory() ? files(path.join(dir,e.name)) : [path.join(dir,e.name)]);
}
function audit(snapshot) {
  const docs = path.join(snapshot,'docs');
  const all = files(docs);
  const dirs = fs.existsSync(docs) ? fs.readdirSync(docs,{withFileTypes:true}).filter(e=>e.isDirectory()).map(e=>e.name) : [];
  const markdown = all.filter(f=>/\.md$/i.test(f));
  const nested = markdown.map(f=>path.relative(snapshot,f).replaceAll('\\','/')).filter(f=>f.split('/').length>2 && !f.startsWith('docs/记录 Records/'));
  const broken = [];
  for (const file of [...markdown, ...['README.md','REPO.md','AGENTS.md'].map(n=>path.join(snapshot,n)).filter(f=>fs.existsSync(f))]) {
    const text = fs.readFileSync(file,'utf8').replace(/```[^]*?```/g,s=>s.replace(/[^\n]/g,' '));
    for (const match of text.matchAll(/!?\[[^\]\n]*\]\((<[^>]+>|[^)\n]+)\)/g)) {
      let target=match[1].replace(/^<|>$/g,'').replace(/\s+["'][^]*$/, '');
      if (/^(?:[a-z]+:|#|\/\/)/i.test(target)) continue;
      target=target.split('#')[0].split('?')[0];
      try {target=decodeURIComponent(target);} catch {}
      if (!target) continue;
      const dest=path.resolve(path.dirname(file),target);
      const inside=path.relative(snapshot,dest).replaceAll('\\','/');
      // Only exported docs and root entry documents are available in this snapshot.
      if (!inside.startsWith('docs/') && !['docs','README.md','REPO.md','AGENTS.md'].includes(inside)) continue;
      if (!fs.existsSync(dest)) broken.push({file:path.relative(snapshot,file).replaceAll('\\','/'), line:text.slice(0,match.index).split('\n').length,target});
    }
  }
  return { docsFiles:all.length,markdownFiles:markdown.length,topDirectories:dirs,nestedMarkdown:nested,brokenDocsLinks:broken,schemeAAligned:nested.length===0 && dirs.every(d=>d==='记录 Records') };
}
async function sync(meta) {
  const name=meta.name;
  const record={name,priority:priority.has(name),defaultBranch:meta.defaultBranchRef?.name};
  try {
    let repo=path.join(repoRoot,name);
    const exists=fs.existsSync(path.join(repo,'.git'));
    if (exists) {
      record.local=repo;
      record.remote=await git(repo,['remote','get-url','origin']);
      if (!record.remote.toLowerCase().includes(`${organization.toLowerCase()}/${name.toLowerCase()}`)) throw new Error('Unexpected origin, kept for manual review');
      record.beforeStatus=await git(repo,['status','--porcelain']);
      record.branch=await git(repo,['branch','--show-current']);
      record.beforeHead=await git(repo,['rev-parse','HEAD']);
      await git(repo,['fetch','--no-tags','origin']);
      record.localAction='fetched-preserved';
      if (!record.beforeStatus && [record.defaultBranch,'dev'].includes(record.branch)) {
        const upstream=`refs/remotes/origin/${record.branch}`;
        const counts=(await git(repo,['rev-list','--left-right','--count',`HEAD...${upstream}`])).split(/\s+/).map(Number);
        if (counts[0]===0 && counts[1]>0) {await git(repo,['merge','--ff-only',upstream]);record.localAction='fast-forwarded';}
        else if (counts[0]===0 && counts[1]===0) record.localAction='already-current';
        else record.localAction='fetched-local-commits-preserved';
      }
      record.afterHead=await git(repo,['rev-parse','HEAD']);
      record.afterStatus=await git(repo,['status','--porcelain']);
      if (record.beforeStatus!==record.afterStatus) record.statusChanged=true;
    } else {
      repo=path.join(root,'mirrors',`${name}.git`);
      fs.mkdirSync(path.dirname(repo),{recursive:true});
      if (!fs.existsSync(repo)) await run('git',['clone','--bare','--filter=blob:none',`https://github.com/${organization}/${name}.git`,repo]);
      await git(repo,['fetch','--no-tags','origin','+refs/heads/*:refs/heads/*']);
      record.localAction='isolated-bare-cache';record.local=repo;
    }
    const refs=await git(repo,['for-each-ref','--format=%(refname)','refs/remotes/origin/','refs/heads/']);
    const candidates=exists?['refs/remotes/origin/dev',`refs/remotes/origin/${record.defaultBranch}`]:['refs/heads/dev',`refs/heads/${record.defaultBranch}`];
    const ref=candidates.find(r=>refs.split('\n').includes(r));
    if (!ref) throw new Error('No usable dev/default reference');
    record.scannedRef=ref;record.sha=await git(repo,['rev-parse',ref]);
    const snapshot=path.join(root,`${snapshotMode}-snapshots`,name,record.sha);
    if (!fs.existsSync(path.join(snapshot,'.snapshot-complete'))) {
      fs.mkdirSync(snapshot,{recursive:true});
      const entries=(await git(repo,['ls-tree','--name-only',ref])).split('\n').filter(n=>snapshotMode==='full' || ['docs','README.md','README_zh.md','AGENTS.md','REPO.md','.gitignore'].includes(n));
      if(entries.length){
        const archive=path.join(root,`${name}.tar`);
        await git(repo,['archive','--format=tar',`--output=${archive}`,ref,'--',...entries]);
        await run(flags.python || process.env.PYTHON || 'python',[path.join(__dirname,'extract_utf8.py'),archive,snapshot]);
        fs.unlinkSync(archive);
      }
      fs.writeFileSync(path.join(snapshot,'.snapshot-complete'),record.sha);
    }
    record.snapshot=snapshot;record.snapshotType=snapshotMode;record.audit=audit(snapshot);
    record.openPRs=JSON.parse(await run('gh',['pr','list','--repo',`${organization}/${name}`,'--state','open','--limit','50','--json','number,title,baseRefName,headRefName,url']));
    record.status='ok';
  } catch(error) {record.status='error';record.error=error.message;}
  fs.mkdirSync(path.join(root,'receipts'),{recursive:true});
  fs.writeFileSync(path.join(root,'receipts',`${name}.json`),JSON.stringify(record,null,2));
  console.log(`${name}: ${record.status} ${record.localAction||''} ${record.audit?`dirs=${record.audit.topDirectories.length} nested=${record.audit.nestedMarkdown.length}`:record.error}`);
  return record;
}
async function main(){
  let repos=JSON.parse(await run('gh',['repo','list',organization,'--no-archived','--limit','250','--json','name,defaultBranchRef,isFork']));
  if (priority.size) repos = repos.filter(r => priority.has(r.name));
  fs.writeFileSync(path.join(root,'repositories.json'),JSON.stringify(repos,null,2));
  let cursor=0;const rows=[];
  await Promise.all(Array.from({length:4},async()=>{while(cursor<repos.length){const meta=repos[cursor++]; const previous=path.join(root,'receipts',`${meta.name}.json`); if(process.argv.includes('--retry-failed') && fs.existsSync(previous)){const record=JSON.parse(fs.readFileSync(previous,'utf8'));if(record.status==='ok'){record.audit=audit(record.snapshot);fs.writeFileSync(previous,JSON.stringify(record,null,2));rows.push(record);continue;}} rows.push(await sync(meta));}}));
  rows.sort((a,b)=>a.name.localeCompare(b.name));
  fs.writeFileSync(path.join(root,'results.json'),JSON.stringify(rows,null,2));
  const lines=['# 本地同步与 docs 检查','',`已检查 ${rows.length} 个未归档组织仓库。扫描内容来自每仓最新 dev，没有 dev 时采用默认分支。`,'','| 仓库 | 本地同步 | docs 子目录 | 根目录外 Markdown | docs 断链 | 本地快照 |','| --- | --- | --- | --- | --- | --- |'];
  for(const r of rows) lines.push(`| ${r.name} | ${r.status==='ok'?r.localAction:r.error.replaceAll('|','/')} | ${(r.audit?.topDirectories||[]).join('、')} | ${r.audit?.nestedMarkdown.length??'未核'} | ${r.audit?.brokenDocsLinks.length??'未核'} | ${r.snapshot?`[查看](<${r.snapshot.replaceAll('\\','/')}/docs>)`:''} |`);
  lines.push('','断链检查覆盖已导出的 docs 和根入口文件，源码、外部资源和章节锚点不在本次检查范围。逐仓提交号、原工作树状态和完整路径见 results.json。');
  fs.writeFileSync(path.join(root,'本地同步与检查.md'),lines.join('\n'));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
