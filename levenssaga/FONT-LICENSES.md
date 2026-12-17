# Font licences

The reader fonts are stored in `themes/sagaoflife/static/fonts/`.
Each file is a WOFF2 subset containing only the characters used by this site.
The original licences are stored next to the files under `fonts/licenses/`.

| Font | Local folder | Files | Licence source |
| --- | --- | --- | --- |
| Libre Baskerville | `baskerville` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/librebaskerville/OFL.txt |
| EB Garamond | `garamond` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/ebgaramond/OFL.txt |
| Merriweather | `merriweather` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/merriweather/OFL.txt |
| Libre Caslon Text | `caslon` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/librecaslontext/OFL.txt |
| Roboto Serif | `roboto-serif` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/robotoserif/OFL.txt |
| Vollkorn | `vollkorn` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/vollkorn/OFL.txt |
| Literata | `literata` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/literata/OFL.txt |
| IM Fell English | `imfell` | 2 | https://raw.githubusercontent.com/google/fonts/main/ofl/imfellenglish/OFL.txt |
| Merriweather Sans | `merriweather-sans` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/merriweathersans/OFL.txt |
| Cabin | `cabin` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/cabin/OFL.txt |
| Open Sans | `open-sans` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/opensans/OFL.txt |
| Roboto | `roboto` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/roboto/OFL.txt |
| Bellota Text | `bellota-text` | 2 | https://raw.githubusercontent.com/google/fonts/main/ofl/bellotatext/OFL.txt |
| Balsamiq Sans | `balsamiq-sans` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/balsamiqsans/OFL.txt |
| Grandstander | `grandstander` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/grandstander/OFL.txt |
| Nunito | `nunito` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/nunito/OFL.txt |
| Mali | `mali` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/mali/OFL.txt |
| Comic Neue | `comic-neue` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/comicneue/OFL.txt |
| Bellota | `bellota` | 2 | https://raw.githubusercontent.com/google/fonts/main/ofl/bellota/OFL.txt |
| Overlock | `overlock` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/overlock/OFL.txt |
| Simonetta | `simonetta` | 3 | https://raw.githubusercontent.com/google/fonts/main/ofl/simonetta/OFL.txt |

The default Gentium Book Plus and Camelot Caps files are self-hosted in
`themes/sagaoflife/static/css/`.

Regenerate after adding new characters or stories (from the site folder):

```bash
python ../../scripts/fetch-fonts.py
```
