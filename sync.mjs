// Gathers "your everything" into sync.json for the task world and the desktop pet:
// every git repo found in the folders below (activity, last commit, unsaved work), and the notes
// and reports in the Website business folder (titles, when they changed, which projects they mention).
// Nothing leaves this computer. Run: node sync.mjs   (the viewer and the pet read sync.json)
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const HOME = os.homedir().replace(/\\/g, '/');
const ROOTS = ['C:/', HOME, 'C:/QUEST-Learn', `${HOME}/OneDrive/Desktop`, `${HOME}/studio-world/client-edits`, `${HOME}/Website business`];
const NOTES = `${HOME}/Website business`;
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), 'sync.json');

// which constellation each project belongs to
const GROUPS = [
  ['clients', 'Client sites', /boba|jenny|dairy|mensi|healthy|soft-hours|juice/i],
  ['studio', 'Athens Studio', /studio-world|hud|task world/i],
  ['school', 'School', /deca|hosa|quest/i],
  ['apps', 'Apps and experiments', /./],
];

const git = (dir, ...args) => { try { return execFileSync('git', ['-C', dir, ...args], { encoding: 'utf8', timeout: 8000, stdio: ['ignore', 'pipe', 'ignore'] }).trim(); } catch { return ''; } };

function findRepos() {
  const seen = new Set(), out = [];
  for (const root of ROOTS) {
    let names = [];
    try { names = fs.readdirSync(root); } catch { continue; }
    for (const n of names) {
      const dir = path.join(root, n).replace(/\\/g, '/');
      if (seen.has(dir.toLowerCase())) continue;
      if (!fs.existsSync(path.join(dir, '.git'))) continue;
      seen.add(dir.toLowerCase()); out.push(dir);
    }
  }
  return out;
}

const now = Date.now(), DAY = 86400000;
const repos = findRepos().map((dir) => {
  const name = path.basename(dir);
  const remote = git(dir, 'remote', 'get-url', 'origin').replace(/\.git$/, '').replace(/^https:\/\/[^@]+@/, 'https://');
  const last = Number(git(dir, 'log', '-1', '--format=%ct')) * 1000 || 0;
  const commits = Number(git(dir, 'rev-list', '--count', 'HEAD')) || 0;
  const recent = git(dir, 'log', '--since=14.days', '--format=%ct').split('\n').filter(Boolean).map((t) => Number(t) * 1000);
  const unsaved = git(dir, 'status', '--porcelain').split('\n').filter(Boolean).length;
  const ahead = Number(git(dir, 'rev-list', '--count', '@{u}..HEAD')) || 0;
  const group = GROUPS.find(([, , re]) => re.test(name))[0];
  const needs = [unsaved && `${unsaved} unsaved change${unsaved > 1 ? 's' : ''}`, ahead && `${ahead} commit${ahead > 1 ? 's' : ''} not pushed`, !remote && 'not on GitHub'].filter(Boolean);
  return { id: `repo:${name}`, type: 'repo', name, path: dir, remote: remote || null, group, commits, recent: recent.length, last, unsaved, ahead, needs,
           commitTimes: recent.slice(0, 40) };
}).sort((a, b) => a.last - b.last);   // oldest first, so the first repo takes Socket_01

const notes = [];
for (const f of fs.readdirSync(NOTES)) {
  if (!/\.md$/i.test(f) || /^claude\.md$/i.test(f)) continue;
  const p = path.join(NOTES, f), st = fs.statSync(p), text = fs.readFileSync(p, 'utf8').toLowerCase();
  const mentions = repos.filter((r) => {
    const words = r.name.toLowerCase().replace(/[-_]/g, ' ').split(' ').filter((w) => w.length > 3);
    return words.some((w) => text.includes(w));
  }).map((r) => r.id);
  const today = now - st.mtimeMs < DAY;
  notes.push({ id: `note:${f}`, type: today ? 'report' : 'note', name: f.replace(/\.md$/i, ''), path: p.replace(/\\/g, '/'), changed: st.mtimeMs, today, mentions });
}

// links: each project to its constellation, each note to the projects it mentions
const groups = GROUPS.map(([id, name]) => ({ id: `group:${id}`, type: 'group', name })).filter((g) => repos.some((r) => `group:${r.group}` === g.id));
const links = [
  ...repos.map((r) => ({ a: r.id, b: `group:${r.group}`, kind: 'group' })),
  ...notes.flatMap((n) => n.mentions.map((m) => ({ a: n.id, b: m, kind: 'mention' }))),
];

const todayReports = notes.filter((n) => n.type === 'report');
const needYou = repos.filter((r) => r.needs.length);
const day = {
  line: `${todayReports.length} report${todayReports.length === 1 ? '' : 's'} today, ${needYou.length} project${needYou.length === 1 ? '' : 's'} need${needYou.length === 1 ? 's' : ''} you`,
  reports: todayReports.map((n) => ({ name: n.name, path: n.path })),
  needs: needYou.slice(0, 6).map((r) => ({ name: r.name, path: r.path, why: r.needs.join(', ') })),
  busiest: [...repos].sort((a, b) => b.recent - a.recent).slice(0, 3).filter((r) => r.recent).map((r) => ({ name: r.name, recent: r.recent })),
};

fs.writeFileSync(OUT, JSON.stringify({ at: now, day, repos, notes, groups, links }, null, 1));
console.log(`sync.json: ${repos.length} repos, ${notes.length} notes, ${links.length} links. ${day.line}`);
