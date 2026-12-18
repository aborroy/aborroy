{% set s = config.personal_info.social %}
{% macro pic(path, alt, width="100%") -%}
<picture><source media="(prefers-color-scheme: dark)" srcset="{{ path }}-dark.svg"><img src="{{ path }}-light.svg" alt="{{ alt }}" width="{{ width }}"></picture>
{%- endmacro %}
{% macro cards(repos) -%}
<p>
{% for r in repos %}
<a href="{{ r.html_url }}">{{ pic(r.card, r.name ~ ": " ~ r.description, "49%") }}</a>
{% endfor %}
</p>
{%- endmacro %}
<p align="center">{{ pic(figures.header, config.personal_info.name ~ ", " ~ config.personal_info.title) }}</p>

<p align="center">
  <a href="https://www.youtube.com/@{{ s.youtube }}"><img src="https://img.shields.io/badge/YouTube-@{{ s.youtube }}-FF0000?logo=youtube&logoColor=white" alt="YouTube"></a>
  <a href="https://www.linkedin.com/in/{{ s.linkedin }}"><img src="https://img.shields.io/badge/LinkedIn-{{ s.linkedin }}-0A66C2?logo=linkedin&logoColor=white" alt="LinkedIn"></a>
  <a href="https://{{ s.mastodon }}"><img src="https://img.shields.io/badge/Mastodon-@angelborroy-6364FF?logo=mastodon&logoColor=white" alt="Mastodon"></a>
  <a href="https://bsky.app/profile/{{ s.bluesky }}"><img src="https://img.shields.io/badge/Bluesky-angelborroy-0285FF?logo=bluesky&logoColor=white" alt="Bluesky"></a>
  <a href="https://x.com/{{ s.twitter }}"><img src="https://img.shields.io/badge/X-@{{ s.twitter }}-000000?logo=x&logoColor=white" alt="X"></a>
</p>

I am a Developer Evangelist at [Hyland](https://www.hyland.com) and a [Docker Captain](https://www.docker.com/captains/). I work on Alfresco Community Edition and Hyland OpenArch. I write open source tools for content management, search and RAG. I also teach cryptography and cybersecurity at [Universidad San Jorge](https://usj.es) in Zaragoza.

Most of my code is not in this account. It is in the [Alfresco](https://github.com/Alfresco) and [AlfrescoLabs](https://github.com/AlfrescoLabs) organizations. This page brings it together.

{% if figures.weekly %}
{{ pic(figures.weekly, weeks_total ~ " contributions in the last 12 months") }}

{% endif %}
{% if figures.releases %}
{{ pic(figures.releases, "Releases " ~ release_period ~ ": " ~ release_rows|map("first")|join(", ")) }}

{% endif %}
{{ pic(figures.split, "Commits: Alfresco " ~ org_by_login.Alfresco.stats.commits ~ ", AlfrescoLabs " ~ org_by_login.AlfrescoLabs.stats.commits ~ ", " ~ config.personal_info.name ~ " " ~ own_commits) }}

{% for org in orgs if org.section is not false %}
## <img src="https://github.com/{{ org.login }}.png" width="24" alt=""> {{ org.title }}

{{ org.summary }} {% if org.stats.prs %}{{ org.stats.prs }} pull requests, {{ org.stats.prs_merged }} merged.{% endif %}

{{ cards(org.repos) }}

{% endfor %}
{% for org in orgs if org.section is false %}
I also send documentation pull requests to [{{ org.repos[0].full_name }}]({{ org.repos[0].html_url }}) ({{ org.stats.prs }} so far).
{% endfor %}

## Featured projects in this account

{{ cards(featured) }}

## Teaching and older work

{% for account in other_accounts %}
**[{{ account.login }}](https://github.com/{{ account.login }})**: {{ account.summary }}

{% if account.style == "list" %}
{% for r in account.repos %}
- [{{ r.name }}]({{ r.html_url }}): {{ r.description }}
{% endfor %}
{% else %}
{{ cards(account.repos) }}
{% endif %}

{% endfor %}
## Writing and videos

- [Hyland OpenArch group](https://community.hyland.com/group/26-hyland-openarch) on Hyland Community: blog posts about each release
- [Alfresco Blog](https://community.hyland.com/categories/alfresco-blog) on Hyland Community
- [YouTube @{{ s.youtube }}](https://www.youtube.com/@{{ s.youtube }}): demos, tutorials and Tech Talk Live sessions
- [Programming and So]({{ config.personal_info.website }}): personal blog

## All {{ total_repos }} repositories in this account

{% for key, category in categories.items() %}
<details>
<summary><b>{{ category.title }}</b> ({{ category.repos|length }})</summary>
<br>

{% for r in category.repos %}
- [{{ r.name }}]({{ r.html_url }}){% if r.stars %} ({{ r.stars }} stars){% endif %}{% if r.description %}: {{ r.description }}{% endif %}
{% endfor %}

</details>

{% endfor %}
<sub>Technologies: {{ config.technologies | join(', ') }}.</sub>

<sub>Commits count the default branch of each repository. AlfrescoLabs projects are community projects, not official Hyland products. A GitHub Action builds this page every week. Last update: {{ last_updated }}.</sub>
