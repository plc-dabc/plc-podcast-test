import re, sys, uuid, urllib.parse, json
src = open('../libsyn-export/da-libsyn-feed.xml', encoding='utf-8').read()
sizes = {}
for line in open('r2-da.tsv'):
    s, k = line.rstrip('\n').split('\t'); sizes[k] = int(s)
HOST = 'podcast.differentlyaligned.com'
FEED = f'https://{HOST}/da/feed.xml'
PG = str(uuid.uuid5(uuid.UUID('ead4c236-bf58-58c6-a2c6-a6b28d128cb6'), f'{HOST}/da/feed.xml'))
def base(u): return urllib.parse.unquote(urllib.parse.urlparse(u).path.rsplit('/', 1)[-1])
problems, transcripts = [], []
out = src
out = out.replace('https://rss.libsyn.com/shows/504108/destinations/4318528.xml', FEED)
out = re.sub(r'\n\s*xmlns:libsyn="[^"]*"', '', out)
out = re.sub(r'\n[ \t]*<generator>.*?</generator>', '', out)
out = re.sub(r'\n[ \t]*<libsyn:[^>]*>.*?</libsyn:[^>]*>', '', out)
out = re.sub(r'\n[ \t]*<libsyn:[^>]*/>', '', out)
out = re.sub(r'\n[ \t]*<libsyn:([a-z-]+)>.*?</libsyn:\1>', '', out, flags=re.S)
out = out.replace('<podcast:locked', f'<podcast:guid>{PG}</podcast:guid>\n    <podcast:locked', 1)
items = re.split(r'(?=<item>)', out)
head, items = items[0], items[1:]
def art(m):
    k = 'da/art/' + base(m.group(2))
    if k not in sizes: problems.append('missing art ' + k)
    return m.group(1) + f'https://{HOST}/' + k + m.group(3)
head = re.sub(r'(<url>|href=")(https://static\.libsyn\.com/[^"<]+)(</url>|")', art, head)
new = []
for it in items:
    guid = re.search(r'<guid[^>]*><!\[CDATA\[(.*?)\]\]></guid>', it).group(1)
    em = re.search(r'<enclosure url="([^"]+)" length="(\d+)"', it)
    k = 'da/audio/' + base(em.group(1))
    if k not in sizes: problems.append('missing audio ' + k)
    elif sizes[k] != int(em.group(2)): problems.append(f'size {k} feed {em.group(2)} r2 {sizes[k]}')
    length = sizes.get(k, em.group(2))
    url = f'https://op3.dev/e,pg={PG}/{HOST}/' + urllib.parse.quote(k)
    it = it.replace(em.group(0), f'<enclosure url="{url}" length="{length}"')
    it = re.sub(r'(href=")(https://static\.libsyn\.com/[^"]+\.(?:png|jpg|jpeg))(")', art, it, flags=re.I)
    def tr(m):
        transcripts.append(m.group(2)); return m.group(1) + f'https://{HOST}/da/transcripts/' + urllib.parse.quote(base(m.group(2))) + m.group(3)
    it = re.sub(r'(<podcast:transcript url=")(https://static\.libsyn\.com/[^"]+)(")', tr, it)
    it = re.sub(r'<link><!\[CDATA\[https://d620b8fb[^\]]*\]\]></link>', '<link><![CDATA[https://differentlyaligned.com/podcast]]></link>', it)
    new.append(it)
out = head + ''.join(new)
out = re.sub(r'\n[ \t]*\n([ \t]*\n)+', '\n\n', out)
open('./feed.xml', 'w', encoding='utf-8').write(out)
json.dump(transcripts, open('./transcripts.json', 'w'), indent=0)
left = sorted(set(re.findall(r'https?://[a-z0-9.-]*libsyn\.com[^"<> \]]*', out)))
print('podcast guid', PG); print('items', len(new), 'transcripts', len(transcripts)); print('problems', problems); print('libsyn left', left)
