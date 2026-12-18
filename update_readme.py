# update_readme.py
"""Build README.md from template.md, config.json and public GitHub data.

Public data from organizations with SAML single sign-on (Alfresco, Hyland) is not
returned to a token that is not authorized for that organization. Search and event
calls therefore run without a token first and use the token only as a fallback.
"""
import json
import os
import re
import shutil
import sys
import time
from datetime import date, datetime, timedelta, timezone

import requests
from dateutil import parser
from jinja2 import Template

import svg

API = 'https://api.github.com'
TOKEN = os.environ.get('GITHUB_TOKEN')
USERNAME = os.environ.get('USERNAME', 'aborroy')
ASSETS = 'assets'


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


def repo_info(full_name, username, role='', note='', description=None):
    data = api_get(f'repos/{full_name}')
    if not data or data.get('private'):
        print(f'  skipping {full_name}')
        return None
    release_dates, latest = get_releases(full_name)
    return {
        'full_name': full_name,
        'name': data['name'],
        'release_dates': release_dates,
        'latest_release': latest,
        'html_url': data['html_url'],
        'description': description or clean(data.get('description')),
        'stars': data['stargazers_count'],
        'language': data.get('language') or '',
        'show_release': role.startswith(('Author', 'Maintainer')) or not role,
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


def get_releases(full_name):
    """Published release dates and the latest tag of a repository."""
    data = api_get(f'repos/{full_name}/releases', {'per_page': 100}) or []
    published = [r for r in data if r.get('published_at') and not r.get('draft')]
    dates = [parser.parse(r['published_at']).date() for r in published]
    latest = published[0]['tag_name'] if published else None
    return dates, latest


def get_weekly_contributions(username):
    """Contribution counts per week for the last 12 months (GraphQL needs a token)."""
    if not TOKEN:
        return []
    query = ('query($login: String!) { user(login: $login) { contributionsCollection { '
             'contributionCalendar { weeks { firstDay contributionDays { contributionCount } } } } } }')
    response = requests.post(f'{API}/graphql', json={'query': query, 'variables': {'login': username}},
                             headers={'Authorization': f'Bearer {TOKEN}'}, timeout=30)
    if response.status_code != 200 or 'errors' in response.json():
        print(f'  graphql -> {response.status_code}')
        return []
    weeks = response.json()['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return [(date.fromisoformat(w['firstDay']), sum(d['contributionCount'] for d in w['contributionDays']))
            for w in weeks]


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


# Disclaimers that the page footer already states once for all projects
DISCLAIMER = re.compile(r'\s*(AlfrescoLabs project,? )?(not supported by Hyland|not an official Hyland product)\.?',
                        re.IGNORECASE)


def clean(text):
    """Plain ASCII descriptions without repeated disclaimers."""
    if not text:
        return ''
    text = DISCLAIMER.sub('', text).rstrip(' .') + ('.' if text.rstrip().endswith('.') else '')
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


def write_figure(name, draw, *args):
    """Write a light and a dark version of a figure to assets/."""
    for mode, theme in svg.THEMES.items():
        with open(os.path.join(ASSETS, f'{name}-{mode}.svg'), 'w') as f:
            f.write(draw(*args, theme))
    return f'assets/{name}'


def slug(full_name):
    return full_name.replace('/', '--').lower()


def main():
    with open('config.json') as f:
        config = json.load(f)

    print(f'Fetching repositories for {USERNAME}...')
    own_repos = get_user_repos(USERNAME)
    by_name = {r['name']: simplify(r) for r in own_repos}
    own_stars = sum(r['stargazers_count'] for r in own_repos)

    orgs = []
    for org in config['orgs']:
        print(f'Organization {org["login"]}...')
        repos = [repo_info(r['repo'], USERNAME, r.get('role', ''), r.get('note', ''),
                           r.get('description')) for r in org['repos']]
        repos = sorted((r for r in repos if r), key=lambda r: r['commits'] or 0, reverse=True)
        orgs.append({**org, 'stats': org_stats(org['login'], USERNAME), 'repos': repos})
    own_commits = search_count('commits', f'author:{USERNAME} user:{USERNAME}')

    featured = [repo_info(by_name[n]['full_name'], USERNAME)
                for n in config['featured_repos'] if n in by_name]
    featured = sorted((r for r in featured if r), key=lambda r: r['stars'], reverse=True)

    other_accounts = []
    for account in config['other_accounts']:
        print(f'Account {account["login"]}...')
        user = api_get(f'users/{account["login"]}') or {}
        repos = [repo_info(f'{account["login"]}/{name}', account['login'])
                 for name in account['repos']]
        other_accounts.append({**account, 'public_repos': user.get('public_repos'),
                               'repos': [r for r in repos if r]})

    # Releases in the last 12 months, one row per project. The axis starts at the
    # month of the first release in that window, so a young project does not leave
    # most of the chart empty.
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=365)
    release_repos = {r['full_name']: r for org in orgs for r in org['repos']}
    for full_name in config.get('release_repos', []):
        if full_name not in release_repos:
            info = repo_info(full_name, USERNAME)
            if info:
                release_repos[full_name] = info
    rows = [(r['name'], [d for d in r['release_dates'] if start <= d <= end])
            for r in release_repos.values()]
    rows = sorted((r for r in rows if r[1]), key=lambda r: len(r[1]), reverse=True)
    if rows:
        first = min(d for _, dates in rows for d in dates)
        if first.replace(day=1) > start:
            start = first.replace(day=1)
            period = f"since {start.strftime('%b %Y')}"
        else:
            period = 'in the last 12 months'

    weeks = get_weekly_contributions(USERNAME)

    # Stop before writing anything when the API returned partial data (rate limits,
    # access errors). The job then fails and the previous README stays online.
    problems = [f'{o["login"]} {k}' for o in orgs for k, v in o['stats'].items() if v is None]
    if own_commits is None:
        problems.append('own commits')
    if not weeks:
        problems.append('weekly contributions')
    if problems:
        sys.exit(f'Incomplete data, README not changed: {", ".join(problems)}')
    shutil.rmtree(ASSETS, ignore_errors=True)
    os.makedirs(ASSETS)
    org_by_login = {o['login']: o for o in orgs}
    stats = {o['login']: o['stats'] for o in orgs}
    total_public = len(own_repos) + sum(a['public_repos'] or 0 for a in other_accounts)
    figures = {
        'header': write_figure('header', svg.header, config['personal_info']['name'],
                               config['personal_info']['title'], config['personal_info']['location'], [
                                   ('Commits in Alfresco', stats['Alfresco']['commits']),
                                   ('Commits in AlfrescoLabs', stats['AlfrescoLabs']['commits']),
                                   (f'Releases {period}' if rows else 'Releases', sum(len(d) for _, d in rows)),
                                   ('Public repositories', total_public)]),
        'split': write_figure('commits-split', svg.split_bar, [
            ('Alfresco', stats['Alfresco']['commits']),
            ('AlfrescoLabs', stats['AlfrescoLabs']['commits']),
            (f'{USERNAME} repositories', own_commits)]),
        'releases': write_figure('releases', svg.releases, rows, start, end, period) if rows else None,
        'weekly': write_figure('weekly', svg.weekly_bars, weeks) if weeks else None,
    }

    color_of = {'Alfresco': 0, 'AlfrescoLabs': 1}
    for org in orgs:
        for repo in org['repos']:
            repo['card'] = write_figure(f'card-{slug(repo["full_name"])}', svg.card, repo,
                                        color_of.get(org['login'], 2))
    for repo in featured:
        repo['card'] = write_figure(f'card-{slug(repo["full_name"])}', svg.card, repo, 2)
    for account in other_accounts:
        for repo in account['repos']:
            repo['card'] = write_figure(f'card-{slug(repo["full_name"])}', svg.card, repo, 2)

    with open('template.md') as f:
        template = Template(f.read(), trim_blocks=True, lstrip_blocks=True)

    readme = template.render(
        config=config,
        figures=figures,
        featured=featured,
        orgs=orgs,
        org_by_login=org_by_login,
        other_accounts=other_accounts,
        categories=categorize_repositories(own_repos),
        total_repos=len(own_repos),
        own_stars=own_stars,
        own_commits=own_commits,
        release_rows=rows,
        release_period=period if rows else '',
        weeks_total=sum(c for _, c in weeks),
        last_updated=datetime.now(timezone.utc).strftime('%Y-%m-%d'),
    )
    readme = re.sub(r'\n{3,}', '\n\n', readme)

    with open('README.md', 'w') as f:
        f.write(readme)
    print('README.md updated')


if __name__ == '__main__':
    main()
