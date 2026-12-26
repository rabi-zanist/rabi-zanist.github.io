#!/bin/bash
# puts the site together in the folder site: the zip sets, then what was written in /admin/ and the voices
set -e
for z in $(ls *.zip.part0 | sed 's/.zip.part0//' | grep -vxE "${SKIP:-rabi|site}"); do
  ls $z.zip.part* | head -n "$(cat $z.count 2>/dev/null || echo 99)" | xargs cat > /tmp/$z.zip; unzip -q -o /tmp/$z.zip -d site; rm /tmp/$z.zip
done
cp -r admin site/admin
cp google*.html site/ 2>/dev/null || true   # Google Search Console check file
[ -d voice ] && mkdir -p site/v && find voice -name '*.mp3' -exec cp {} site/v/ \; || true
python3 -c 'import PIL' 2>/dev/null || pip install -q pillow --break-system-packages || true
python3 content/apply.py site
