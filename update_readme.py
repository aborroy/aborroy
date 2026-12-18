# update_readme.py
"""Build README.md from template.md, config.json and public GitHub data.

Public data from organizations with SAML single sign-on (Alfresco, Hyland) is not
returned to a token that is not authorized for that organization. Search and event
calls therefore run without a token first and use the token only as a fallback.
"""
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

import requests
from dateutil import parser
from jinja2 import Template

API = 'https://api.github.com'
TOKEN = os.environ.get('GITHUB_TOKEN')
USERNAME = os.environ.get('USERNAME', 'aborroy')


def api_get(path, params=None, anonymous_first=False):
    """GET a GitHub API path. Returns parsed JSON or None."""
    attempts = [False, True] if anonymous_first else [True, False]
    for use_token in attempts:
        if use_token and not TOKEN:
            continue
        headers = {'Accept': 'application/vnd.github+json'}
        if use_token:
            headers['Authorization'] = f'Bearer {TOKEN}'
        response = requests.get(f'{API}/{path}', headers=headers, params=params, timeout=30)
        if response.status_code == 200:
            return response.json()
        print(f'  {path} -> {response.status_code} ({"token" if use_token else "anonymous"})')
    return None


def get_user_repos(username):
    repos, page = [], 1
    while True:
        page_repos = api_get(f'users/{username}/repos',
                             {'per_page': 100, 'page': page, 'sort': 'updated'})
        if not page_repos:
            break
        repos.extend(page_repos)
        page += 1
    return [r for r in repos if not r['fork']]


def search_count(kind, query):
    """Total count of a commit or issue search."""
    time.sleep(7)  # anonymous search allows 10 requests per minute
    data = api_get(f'search/{kind}', {'q': query, 'per_page': 1}, anonymous_first=True)
    return data['total_count'] if data else None


def user_commits_in_repo(full_name, username):
    """Commits by the user on the default branch, from the contributors list."""
    for page in range(1, 4):
        contributors = api_get(f'repos/{full_name}/contributors', {'per_page': 100, 'page': page})
        if not contributors:
            return None
        for contributor in contributors:
            if contributor.get('login', '').lower() == username.lower():
                return contributor['contributions']
    return None


def repo_info(full_name, username, role='', note=''):
    data = api_get(f'repos/{full_name}')
    if not data or data.get('private'):
        print(f'  skipping {full_name}')
        return None
    return {
        'full_name': full_name,
        'name': data['name'],
        'html_url': data['html_url'],
        'description': clean(data.get('description')),
        'stars': data['stargazers_count'],
        'language': data.get('language') or '',
        'pushed_at': data['pushed_at'][:10],
        'role': role,
        'note': note,
        'commits': user_commits_in_repo(full_name, username),
    }


def org_stats(org, username):
    return {
        'commits': search_count('commits', f'author:{username} org:{org}'),
        'prs': search_count('issues', f'author:{username} org:{org} type:pr'),
        'prs_merged': search_count('issues', f'author:{username} org:{org} type:pr is:merged'),
    }


def get_activity(username, days):
    """Repositories and releases from public events in the last N days."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    events = []
    for page in range(1, 4):
        data = api_get(f'users/{username}/events/public',
                       {'per_page': 100, 'page': page}, anonymous_first=True)
        if not data:
            break
        events.extend(data)

    repos, releases, seen_releases = {}, [], set()
    for event in events:
        created = parser.parse(event['created_at'])
        if created < cutoff:
            continue
        name = event['repo']['name']
        entry = repos.setdefault(name, {'name': name, 'events': 0, 'last': created})
        entry['last'] = max(entry['last'], created)
        entry['events'] += 1
        if event['type'] == 'ReleaseEvent':
            release = event['payload'].get('release') or {}
            key = (name, release.get('tag_name'))
            if release.get('tag_name') and key not in seen_releases:
                seen_releases.add(key)
                releases.append({'repo': name, 'tag': release['tag_name'],
                                 'url': release.get('html_url', ''),
                                 'date': created.strftime('%Y-%m-%d')})

    active = sorted(repos.values(), key=lambda r: r['last'], reverse=True)
    for entry in active:
        entry['last'] = entry['last'].strftime('%Y-%m-%d')
    return active, releases


def categorize_repositories(repos):
    """Group personal repositories. The first category with a matching keyword wins."""
    categories = {
        'ai_rag': {'title': 'AI, RAG and LLM',
                   'keywords': ['ai', 'ml', 'spring-ai', 'llm', 'genai', 'summarizer', 'openai',
                                'ollama', 'rag', 'content-lake', 'e2b', 'embedding']},
        'mcp_agents': {'title': 'MCP servers and agents', 'keywords': ['mcp', 'agent', 'mesh']},
        'docker_k8s': {'title': 'Docker and Kubernetes',
                       'keywords': ['docker', 'kubernetes', 'k8s', 'container', 'helm',
                                    'installer', 'sbom']},
        'search': {'title': 'Search (Solr and OpenSearch)',
                   'keywords': ['solr', 'opensearch', 'search', 'neural-search', 'replication']},
        'alfresco': {'title': 'Alfresco add-ons and tools',
                     'keywords': ['alfresco', 'alf-', 'tengine', 'share', 'content-model', 'hyland']},
        'other': {'title': 'Other projects', 'keywords': []},
    }
    for category in categories.values():
        category['repos'] = []

    for repo in repos:
        if repo['name'] == USERNAME:
            continue
        name = repo['name'].lower()
        topics = [t.lower() for t in repo.get('topics', [])]
        description = (repo.get('description') or '').lower()
        target = 'other'
        for key, category in categories.items():
            if any(k in name or k in topics or k in description for k in category['keywords']):
                target = key
                break
        categories[target]['repos'].append(simplify(repo))

    for category in categories.values():
        category['repos'].sort(key=lambda r: r['stars'], reverse=True)
    return {k: v for k, v in categories.items() if v['repos']}


def clean(text):
    """Keep descriptions plain ASCII so the README stays easy to read and edit."""
    if not text:
        return ''
    replacements = {'—': '-', '–': '-', '‑': '-', '’': "'",
                    '‘': "'", '“': '"', '”': '"', '·': '|',
                    '→': '->'}
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.strip()


def simplify(repo):
    return {
        'name': repo['name'],
        'full_name': repo['full_name'],
        'html_url': repo['html_url'],
        'description': clean(repo.get('description')),
        'stars': repo['stargazers_count'],
        'language': repo.get('language') or '',
    }


def main():
    with open('config.json') as f:
        config = json.load(f)

    print(f'Fetching repositories for {USERNAME}...')
    own_repos = get_user_repos(USERNAME)
    by_name = {r['name']: simplify(r) for r in own_repos}
    own_stars = sum(r['stargazers_count'] for r in own_repos)

    featured = sorted((by_name[n] for n in config['featured_repos'] if n in by_name),
                      key=lambda r: r['stars'], reverse=True)
    missing = [n for n in config['featured_repos'] if n not in by_name]
    if missing:
        print(f'  featured repos not found: {missing}')

    orgs = []
    for org in config['orgs']:
        print(f'Organization {org["login"]}...')
        repos = [repo_info(r['repo'], USERNAME, r.get('role', ''), r.get('note', ''))
                 for r in org['repos']]
        repos = sorted((r for r in repos if r), key=lambda r: r['commits'] or 0, reverse=True)
        orgs.append({**org, 'stats': org_stats(org['login'], USERNAME), 'repos': repos})

    other_accounts = []
    for account in config['other_accounts']:
        print(f'Account {account["login"]}...')
        user = api_get(f'users/{account["login"]}') or {}
        repos = [repo_info(f'{account["login"]}/{name}', account['login'])
                 for name in account['repos']]
        other_accounts.append({**account, 'public_repos': user.get('public_repos'),
                               'repos': [r for r in repos if r]})

    days = config.get('recent_activity_days', 30)
    active, releases = get_activity(USERNAME, days)

    with open('template.md') as f:
        template = Template(f.read(), trim_blocks=True, lstrip_blocks=True)

    readme = template.render(
        config=config,
        featured=featured,
        orgs=orgs,
        other_accounts=other_accounts,
        categories=categorize_repositories(own_repos),
        active=active[:config.get('max_recent_repos', 10)],
        releases=releases[:8],
        activity_days=days,
        total_repos=len(own_repos),
        own_stars=own_stars,
        last_updated=datetime.now(timezone.utc).strftime('%Y-%m-%d'),
    )
    readme = re.sub(r'\n{3,}', '\n\n', readme)

    with open('README.md', 'w') as f:
        f.write(readme)
    print('README.md updated')


if __name__ == '__main__':
    main()
