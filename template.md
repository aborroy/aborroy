{% set s = config.personal_info.social %}
<h1 align="center">{{ config.personal_info.name }}</h1>

<p align="center"><b>{{ config.personal_info.title }}</b><br>{{ config.personal_info.location }}</p>

<p align="center">
  <a href="https://www.docker.com/captains/"><img src="https://img.shields.io/badge/Docker-Captain-2496ED?logo=docker&logoColor=white" alt="Docker Captain"></a>
  <a href="https://github.com/AlfrescoLabs"><img src="https://img.shields.io/badge/AlfrescoLabs-maintainer-0B9444?logo=github" alt="AlfrescoLabs"></a>
  <a href="https://www.youtube.com/@{{ s.youtube }}"><img src="https://img.shields.io/badge/YouTube-@{{ s.youtube }}-FF0000?logo=youtube&logoColor=white" alt="YouTube"></a>
  <a href="https://www.linkedin.com/in/{{ s.linkedin }}"><img src="https://img.shields.io/badge/LinkedIn-{{ s.linkedin }}-0A66C2?logo=linkedin&logoColor=white" alt="LinkedIn"></a>
  <a href="https://{{ s.mastodon }}"><img src="https://img.shields.io/badge/Mastodon-@angelborroy-6364FF?logo=mastodon&logoColor=white" alt="Mastodon"></a>
  <a href="https://bsky.app/profile/{{ s.bluesky }}"><img src="https://img.shields.io/badge/Bluesky-angelborroy-0285FF?logo=bluesky&logoColor=white" alt="Bluesky"></a>
  <a href="https://x.com/{{ s.twitter }}"><img src="https://img.shields.io/badge/X-@{{ s.twitter }}-000000?logo=x&logoColor=white" alt="X"></a>
</p>

I am a Developer Evangelist at [Hyland](https://www.hyland.com). I work on Alfresco Community Edition and Hyland OpenArch. I write open source tools for content management, search and RAG. I also teach cryptography and cybersecurity at [Universidad San Jorge](https://usj.es) in Zaragoza.

Most of my work is not in this account. It is in the [Alfresco](https://github.com/Alfresco) and [AlfrescoLabs](https://github.com/AlfrescoLabs) organizations. This page shows all of it.

## At a glance

| Where | Commits | Pull requests | Notes |
| --- | ---: | ---: | --- |
{% for org in orgs %}
| [{{ org.title }}](https://github.com/{{ org.login }}) | {{ org.stats.commits if org.stats.commits is not none else "-" }} | {{ org.stats.prs if org.stats.prs is not none else "-" }}{% if org.stats.prs_merged %} ({{ org.stats.prs_merged }} merged){% endif %} | {{ org.summary }} |
{% endfor %}
| [{{ config.personal_info.name }}](https://github.com/aborroy) (this account) | | | {{ total_repos }} public repositories, {{ own_stars }} stars |
{% for account in other_accounts %}
| [{{ account.login }}](https://github.com/{{ account.login }}) | | | {{ account.public_repos }} public repositories. {{ account.summary }} |
{% endfor %}

<sub>Commits on default branches, counted by GitHub search. Pull requests include open ones.</sub>

{% for org in orgs if org.section is not false %}
## <img src="https://github.com/{{ org.login }}.png" width="24" alt=""> {{ org.title }}

{{ org.summary }}

| Project | Role | My commits | Stars | Last push |
| --- | --- | ---: | ---: | --- |
{% for r in org.repos %}
| [{{ r.name }}]({{ r.html_url }}){% if r.note %}<br><sub>{{ r.note }}</sub>{% endif %} | {{ r.role }} | {{ r.commits if r.commits is not none else "-" }} | {{ r.stars }} | {{ r.pushed_at }} |
{% endfor %}

{% endfor %}
## Featured projects in this account

| Project | Stars | What it does |
| --- | ---: | --- |
{% for r in featured %}
| [{{ r.name }}]({{ r.html_url }}) | {{ r.stars }} | {{ r.description }} |
{% endfor %}

## Last {{ activity_days }} days

{% if releases %}
**Releases**

{% for rel in releases %}
- [{{ rel.repo }} {{ rel.tag }}]({{ rel.url }}) ({{ rel.date }})
{% endfor %}

{% endif %}
{% if active %}
**Active repositories**

| Repository | Public events | Last activity |
| --- | ---: | --- |
{% for r in active %}
| [{{ r.name }}](https://github.com/{{ r.name }}) | {{ r.events }} | {{ r.last }} |
{% endfor %}

{% endif %}
## Writing and videos

- [Hyland OpenArch group](https://community.hyland.com/group/26-hyland-openarch) on Hyland Community: blog posts about each release
- [Alfresco Blog](https://community.hyland.com/categories/alfresco-blog) on Hyland Community
- [YouTube @{{ s.youtube }}](https://www.youtube.com/@{{ s.youtube }}): demos, tutorials and Tech Talk Live sessions
- [Programming and So]({{ config.personal_info.website }}): personal blog

## Teaching and older work

{% for account in other_accounts %}
**[{{ account.login }}](https://github.com/{{ account.login }})**: {{ account.summary }}

{% for r in account.repos %}
- [{{ r.name }}]({{ r.html_url }}){% if r.language %} `{{ r.language }}`{% endif %}: {{ r.description }}
{% endfor %}

{% endfor %}
## All repositories in this account

{% for key, category in categories.items() %}
<details>
<summary><b>{{ category.title }}</b> ({{ category.repos|length }})</summary>

| Project | Stars | Language | What it does |
| --- | ---: | --- | --- |
{% for r in category.repos %}
| [{{ r.name }}]({{ r.html_url }}) | {{ r.stars }} | {{ r.language }} | {{ r.description }} |
{% endfor %}

</details>

{% endfor %}
## Technologies

{{ config.technologies | join(', ') }}

<sub>AlfrescoLabs projects are community projects, not official Hyland products. This page is built every week by a GitHub Action. Last update: {{ last_updated }}.</sub>
