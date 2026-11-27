"""Collect commit, language, and contribution data for the profile cards."""
import json, os, subprocess, sys
from collections import defaultdict

REPOS_DIR, OUT = sys.argv[1], sys.argv[2]
PUBLIC = {  # local folder -> current GitHub name
    'my-app': 'my-app', 'Tesa-Iot': 'Tesa-Iot', 'Gamex-0': 'Gamex-0',
    'Auralis-fficial': 'Auralis-Official', 'WisdomSport': 'WisdomSport', 'web': 'web',
    'snake-eat-apple-main': 'snake-eat-apple-main', 'Pacman-main': 'Pacman-main',
    'Tetris-Game-main': 'Tetris-Game-main', 'Mycalculator': 'Mycalculator', 'Minigame': 'Minigame',
    'Punnawich-1216-java-labs': 'Punnawich-1216-java-labs',
    'Punnawich-1216-webapp-labss': 'Punnawich-1216-webapp-labs',
}
EMAILS = {'boss_punnawich@kkumail.com', 'boss_punnawich_kkumail.com', 'bosszazazazzxd@gmail.com',
          '105120936+punnawich121-6@users.noreply.github.com'}
EXT = {'.dart': 'Dart', '.ts': 'TypeScript', '.tsx': 'TypeScript', '.js': 'JavaScript', '.jsx': 'JavaScript',
       '.mjs': 'JavaScript', '.py': 'Python', '.java': 'Java', '.html': 'HTML', '.css': 'CSS'}
SKIP = ('node_modules/', 'build/', 'dist/', 'vendor/', '.next/', 'ios/', 'android/', 'macos/', 'linux/',
        'windows/', 'public/', '.dart_tool/')

def git(repo, *a):
    return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, check=True).stdout

monthly = defaultdict(lambda: defaultdict(int))
langs = defaultdict(int)
primary = {}
for folder, name in PUBLIC.items():
    repo = os.path.join(REPOS_DIR, folder)
    git(repo, 'pull', '-q', '--ff-only')
    for line in git(repo, 'log', '--format=%ae|%an|%ad', '--date=format:%Y-%m').splitlines():
        email, author, month = line.split('|')
        if email.lower() in EMAILS or 'punnawich' in author.lower():
            monthly[name][month] += 1
    per = defaultdict(int)
    for path in git(repo, 'ls-files').splitlines():
        ext = os.path.splitext(path)[1].lower()
        if ext not in EXT or any(s in path for s in SKIP) or path.endswith('.min.js'):
            continue
        size = os.path.getsize(os.path.join(repo, path))
        if size > 300_000:  # bundled / generated files
            continue
        per[EXT[ext]] += size
    for k, v in per.items():
        langs[k] += v
    primary[name] = max(per, key=per.get) if per else None

json.dump({'monthly': monthly, 'langs': langs, 'primary': primary}, open(OUT, 'w'), indent=1)
for name, m in sorted(monthly.items(), key=lambda kv: -sum(kv[1].values())):
    print(f'{sum(m.values()):4d} {name:30s} {primary[name]}  {min(m)}..{max(m)}')
tot = sum(langs.values())
print({k: f'{v/tot:.1%}' for k, v in sorted(langs.items(), key=lambda kv: -kv[1])})
