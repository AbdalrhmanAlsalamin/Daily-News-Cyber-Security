# Monitored Sources

Checked on every hourly run. New trustworthy sources may be appended (never removed). Source type tells how far to trust a claim: **Official** (government/vendor disclosure), **Journalism** (independent newsroom), **Vendor research** (security company research), **Vulnerability data** (databases and exploit catalogs), **Community** (aggregators and leak trackers, which need corroboration).

## Core cybersecurity news (checked first on every run)

| Source | Type | How it is collected |
|---|---|---|
| The Hacker News | Journalism | https://feeds.feedburner.com/TheHackersNews + homepage https://thehackernews.com/ |
| BleepingComputer | Journalism | https://www.bleepingcomputer.com/feed/ + homepage |
| SecurityWeek | Journalism | https://www.securityweek.com/feed/ + homepage (the feed can lag, so the homepage is checked too) |
| Dark Reading | Journalism | https://www.darkreading.com/rss.xml + https://www.darkreading.com/latest-news + web search |
| Krebs on Security | Journalism | https://krebsonsecurity.com/feed/ |

## General news (original sources, kept)

| Source | Type | How it is collected |
|---|---|---|
| Reuters | Journalism | Web search (reuters.com cyber / hack / breach) |
| Associated Press | Journalism | Web search (apnews.com) and AP syndication |
| BBC News | Journalism | Web search (bbc.com technology / cyber) |
| CNN | Journalism | Web search |
| The Guardian | Journalism | Web search (theguardian.com/technology/data-computer-security) |
| Al Jazeera | Journalism | Web search |
| The New York Times | Journalism | Web search (headlines only if paywalled) |

## More cybersecurity journalism

| Source | Type | How it is collected |
|---|---|---|
| Hacker News (news.ycombinator.com) | Community | Algolia search API https://hn.algolia.com/api/v1/search_by_date |
| Recorded Future News / The Record | Journalism | https://therecord.media/feed + search |
| Cybersecurity Dive | Journalism | https://www.cybersecuritydive.com/feeds/news/ + search |
| Help Net Security | Journalism | https://www.helpnetsecurity.com/feed/ + search |
| Infosecurity Magazine | Journalism | https://www.infosecurity-magazine.com/rss/news/ + search |
| Security Affairs | Journalism | https://securityaffairs.com/feed + search |
| CyberScoop | Journalism | https://cyberscoop.com/feed/ + search |
| SC Media | Journalism | https://www.scworld.com/ + search |
| DataBreaches.net | Journalism | https://databreaches.net/feed/ + search |
| Cyber Security News | Community | search (used only as a secondary source) |

## Official / government sources

| Source | Type | How it is collected |
|---|---|---|
| CISA (advisories, KEV catalog) | Official | https://www.cisa.gov/news-events/cybersecurity-advisories + KEV mirror https://github.com/cisagov/kev-data |
| CERT/CC | Official | https://kb.cert.org/vuls/ + search |
| FBI Cyber Division / IC3 | Official | https://www.ic3.gov/CSA + search |
| NSA Cybersecurity Advisories | Official | https://www.nsa.gov/Press-Room/Cybersecurity-Advisories-Guidance/ |
| UK NCSC | Official | https://www.ncsc.gov.uk/ + search |
| Australian Cyber Security Centre | Official | https://www.cyber.gov.au/about-us/view-all-content/alerts-and-advisories |
| ENISA | Official | https://www.enisa.europa.eu/ + search |
| Europol | Official | https://www.europol.europa.eu/newsroom + search |
| Canadian Centre for Cyber Security | Official | https://www.cyber.gc.ca/en/alerts-advisories |
| CERT-EU, CERT Polska, JPCERT/CC, other national CERTs | Official | search |
| Microsoft Security Response Center | Official | https://msrc.microsoft.com/update-guide + blog |
| AWS Security Bulletins | Official | https://aws.amazon.com/security/security-bulletins/ |

## Vendor research and threat intelligence

| Source | Type | How it is collected |
|---|---|---|
| Microsoft Security Blog | Vendor research | https://www.microsoft.com/en-us/security/blog/ |
| Google Threat Intelligence / Mandiant | Vendor research | https://cloud.google.com/blog/topics/threat-intelligence |
| Google Security Blog / Project Zero | Vendor research | https://security.googleblog.com/ |
| Cisco Talos | Vendor research | https://blog.talosintelligence.com/ |
| Palo Alto Networks Unit 42 | Vendor research | https://unit42.paloaltonetworks.com/ |
| CrowdStrike | Vendor research | https://www.crowdstrike.com/blog/ |
| Sophos News | Vendor research | https://news.sophos.com/ |
| SentinelOne / SentinelLabs | Vendor research | https://www.sentinelone.com/labs/ |
| Fortinet FortiGuard Labs | Vendor research | https://www.fortinet.com/blog/threat-research |
| Check Point Research | Vendor research | https://research.checkpoint.com/ |
| ESET Research (WeLiveSecurity) | Vendor research | https://www.welivesecurity.com/ |
| Kaspersky Securelist | Vendor research | https://securelist.com/ |
| Trend Micro Research | Vendor research | https://www.trendmicro.com/en_us/research.html |
| Akamai Security Research | Vendor research | https://www.akamai.com/blog/security-research |
| Cloudflare Blog | Vendor research | https://blog.cloudflare.com/tag/security/ |
| Citizen Lab | Research | https://citizenlab.ca/ |
| CloudSEK, SOCRadar, JFrog, Wiz, watchTowr, Rapid7 | Vendor research | search |
| SANS Internet Storm Center | Community | https://isc.sans.edu/ |
| Shadowserver Foundation | Community | https://www.shadowserver.org/news/ |

## Vulnerability and exploit data (used for the Public Exploit / PoC column)

| Source | Type | How it is collected |
|---|---|---|
| NIST NVD | Vulnerability data | https://nvd.nist.gov/vuln/detail/CVE-ID |
| CVE.org | Vulnerability data | https://www.cve.org/CVERecord?id=CVE-ID |
| GitHub Security Advisories | Vulnerability data | https://github.com/advisories |
| CISA KEV | Vulnerability data | KEV catalog (exploited in the wild, which does not mean a public exploit exists) |
| GitHub public repositories | Exploit/PoC | GitHub search API (repositories + code) |
| Nuclei Templates | Exploit/PoC | code search in projectdiscovery/nuclei-templates |
| Metasploit Framework | Exploit/PoC | code search in rapid7/metasploit-framework |
| Exploit-DB | Exploit/PoC | https://www.exploit-db.com/ search by CVE |
| Packet Storm Security | Exploit/PoC | https://packetstorm.news/ search |
| VulnCheck | Vulnerability data | https://vulncheck.com/ (public pages) |

## Breach and ransomware trackers

| Source | Type | How it is collected |
|---|---|---|
| Ransomware.live | Community | https://www.ransomware.live/ (leak-site claims need confirmation) |
| Have I Been Pwned | Community | https://haveibeenpwned.com/PwnedWebsites |
