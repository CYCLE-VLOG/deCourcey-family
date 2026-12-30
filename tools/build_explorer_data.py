#!/usr/bin/env python3
"""
Compile FamilyArchive/archive/{persons,claims,sources} + landing/assets/photos
into /Users/mythosheaton/decourceyFamilyResearch/landing/explorer-data.json.

After changing the archive, also run tools/build_birth_origins.py — it regenerates
birth-origins.js, the map of birth-country flags (anyone born outside Australia).

Strict rules locked by John (2026-12-22):
- Center of fan: George Phillip de Courcey (PER-0006) & Annie Alloway (PER-0007) — Central Union.
- Top 50% (top 180°) of fan: the 4 distinct colored direct ancestor family lines ONLY:
    1. de Courcey (sage)
    2. Strasburg · Jackson · Lahy (terracotta)
    3. Alloway · Newnham (slate blue)
    4. Scott · Beadle (sandstone amber)
- Bottom 50% (bottom 180°) of fan: descendants of George & Annie (toggleable ON/OFF).
- Interactive Map, Timeline, & Artifacts: STRICT direct ancestor bloodline up through George & Annie ONLY.
  No siblings (no Redmond/Francis/Agnes/etc.) and no Louise/descendants on the map.
- Ancestor fan extends to 5 generations (gen 5 ring added 2026-12-22, DEC-0026: Martin Lahy & Bridget Kain,
  and the Strasburg gen-5 pair PER-0068/PER-0069).
"""
import json, pathlib, re

ARCHIVE = pathlib.Path('/Users/mythosheaton/decourceyFamilyResearch/FamilyArchive/archive')
LANDING = pathlib.Path('/Users/mythosheaton/decourceyFamilyResearch/landing')
OUT = LANDING / 'explorer-data.json'

# Load raw archive JSONs
persons_raw = {}
for p in sorted((ARCHIVE / 'persons').glob('PER-*.json')):
    d = json.loads(p.read_text())
    persons_raw[d['id']] = d

claims_raw = []
for p in sorted((ARCHIVE / 'claims').glob('CLM-*.json')):
    claims_raw.append(json.loads(p.read_text()))

sources_raw = {}
for p in sorted((ARCHIVE / 'sources').glob('SRC-*.json')):
    d = json.loads(p.read_text())
    sources_raw[d['id']] = d

# Strict direct bloodline ancestors (George & Annie + their 4 ancestor lines — ZERO siblings/collaterals)
DIRECT_BLOODLINE_IDS = {
    'PER-0006', 'PER-0007',
    # 1. de Courcey (George paternal)
    'PER-0005', 'PER-0001', 'PER-0002', 'PER-0003', 'PER-0004', 'PER-0047', 'PER-0050',
    # Cassidy: possible father of Ellen Cassidy (PER-0002) — one compiled tree, Possible (DEC-0032, CLM-0396)
    'PER-0086',
    # 2. Strasburg / Jackson / Lahy (George maternal)
    'PER-0008', 'PER-0009', 'PER-0010', 'PER-0011', 'PER-0012', 'PER-0013', 'PER-0014', 'PER-0043', 'PER-0044',
    # Lahy (parents of Mary Lahy PER-0043 — Fleming 2019/2023; DEC-0021/DEC-0022; fan gen 5)
    'PER-0059', 'PER-0060',
    # Strasburg line beyond D05 (Geneanet mhayda, Possible): parents of PER-0011 and PER-0012, and their parents
    'PER-0066', 'PER-0067', 'PER-0070', 'PER-0071', 'PER-0068', 'PER-0069',
    # 3. Alloway / Newnham (Annie paternal)
    'PER-0015', 'PER-0017', 'PER-0018', 'PER-0048', 'PER-0049', 'PER-0021', 'PER-0022', 'PER-0055', 'PER-0056',
    # 4. Scott / Beadle (Annie maternal)
    'PER-0016', 'PER-0019', 'PER-0020', 'PER-0058', 'PER-0057', 'PER-0023', 'PER-0024', 'PER-0025',
}

# Canonical direct-ancestor parent links
PARENTS = {
    'PER-0006': ('PER-0005', 'PER-0008'),
    'PER-0007': ('PER-0015', 'PER-0016'),
    'PER-0005': ('PER-0001', 'PER-0002'),
    'PER-0002': ('PER-0086', None),   # Thomas Cassidy — Possible father, CLM-0396 (DEC-0032)
    'PER-0001': ('PER-0003', 'PER-0004'),
    'PER-0003': ('PER-0047', 'PER-0050'),
    'PER-0008': ('PER-0009', 'PER-0010'),
    'PER-0009': ('PER-0011', 'PER-0012'),
    'PER-0011': ('PER-0066', 'PER-0067'),
    'PER-0012': ('PER-0070', 'PER-0071'),
    'PER-0066': ('PER-0068', 'PER-0069'),
    'PER-0010': ('PER-0013', 'PER-0014'),
    'PER-0014': ('PER-0044', 'PER-0043'),
    'PER-0043': ('PER-0059', 'PER-0060'),   # Martin Lahy & Bridget Kain (Probable, CLM-0221/0222)
    'PER-0015': ('PER-0017', 'PER-0018'),
    'PER-0017': ('PER-0048', 'PER-0049'),
    'PER-0018': ('PER-0021', 'PER-0022'),
    'PER-0021': ('PER-0055', 'PER-0056'),
    'PER-0016': ('PER-0019', 'PER-0020'),
    'PER-0019': ('PER-0058', 'PER-0057'),
    'PER-0020': ('PER-0024', 'PER-0025'),
}

SPOUSES = [
    ('PER-0006', 'PER-0007', '30 May 1936', 'Queensland'),
    ('PER-0005', 'PER-0008', '8 Mar 1901', 'Queensland'),
    ('PER-0001', 'PER-0002', 'c. 1873–1879', 'Unrecorded'),
    ('PER-0003', 'PER-0004', 'c. 1849', 'Limehouse (unproven)'),
    ('PER-0047', 'PER-0050', '6 Feb 1820', 'Ringrone, Co. Cork (candidate)'),
    ('PER-0009', 'PER-0010', '24 Jun 1871', 'Queensland'),
    ('PER-0011', 'PER-0012', '', 'Uckermark, Brandenburg (probable)'),
    ('PER-0066', 'PER-0067', '18 Apr 1820', 'Melzow, Angermünde (Confirmed; day reads 16 or 18 April)'),
    ('PER-0068', 'PER-0069', '', 'Melzow, Angermünde (Possible)'),
    ('PER-0070', 'PER-0071', '', 'Fergitz, Templin (Possible)'),
    ('PER-0013', 'PER-0014', '26 Dec 1843', 'St Philip’s, Sydney'),
    ('PER-0044', 'PER-0043', 'c. 1820s', 'Co. Kilkenny, Ireland'),
    ('PER-0059', 'PER-0060', '', 'Johnswell, Co. Kilkenny (probable)'),
    ('PER-0015', 'PER-0016', '4 Sep 1896', 'Comet, Queensland'),
    ('PER-0017', 'PER-0018', '6 Aug 1865', 'St John’s, Chatham, Kent'),
    ('PER-0048', 'PER-0049', '', 'Berkshire / Kent'),
    ('PER-0021', 'PER-0022', '', 'Chatham, Kent'),
    ('PER-0055', 'PER-0056', '5 Aug 1799', 'Bermondsey, London'),
    ('PER-0019', 'PER-0020', '1865', 'London / Kent'),
    ('PER-0058', 'PER-0057', '13 Nov 1832', 'Aldbury, Hertfordshire'),
    ('PER-0024', 'PER-0025', '', 'Kent, England'),
]

# Top-50% (top 180°) Ancestor Fan tree:
# 4 distinct quadrants across the top semicircle:
#   sector 0 (-90°..-45°):  de Courcey        (rooted at PER-0005 Andrew)
#   sector 1 (-45°..0°):    Strasburg/Jackson (rooted at PER-0008 Mabel)
#   sector 2 (0°..+45°):    Alloway/Newnham   (rooted at PER-0015 Silas)
#   sector 3 (+45°..+90°):  Scott/Beadle      (rooted at PER-0016 Emma Jane)
ANCESTOR_SLOTS = {}
SECTOR_ROOTS = [
    (0, 'PER-0005', 'decourcey'),
    (1, 'PER-0008', 'strasburg'),
    (2, 'PER-0015', 'alloway'),
    (3, 'PER-0016', 'scott'),
]

LINE_OF = {'PER-0006': 'decourcey', 'PER-0007': 'alloway'}
REL_LABEL = {
    'PER-0006': 'Central Anchor · Father',
    'PER-0007': 'Central Union · Wife of George',
}

GEN_REL_NAMES = {
    (1, 0): 'George’s father (de Courcey line)',
    (1, 1): 'George’s mother (Strasburg line)',
    (1, 2): 'Annie’s father (Alloway line)',
    (1, 3): 'Annie’s mother (Scott line)',
}

def fill_anc(pid, gen, idx, line, side_label, is_mother=False):
    if not pid or gen > 5:
        return
    ANCESTOR_SLOTS[f'{gen}:{idx}'] = pid
    LINE_OF[pid] = line
    if pid not in REL_LABEL:
        if gen == 1:
            REL_LABEL[pid] = GEN_REL_NAMES[(1, idx)]
        elif gen == 2:
            REL_LABEL[pid] = f'{side_label} {"grandmother" if is_mother else "grandfather"}'
        elif gen == 3:
            REL_LABEL[pid] = f'{side_label} great-{"grandmother" if is_mother else "grandfather"}'
        elif gen == 4:
            REL_LABEL[pid] = f'{side_label} 2nd great-{"grandmother" if is_mother else "grandfather"}'
        else:
            REL_LABEL[pid] = f'{side_label} 3rd great-{"grandmother" if is_mother else "grandfather"}'
    f, m = PARENTS.get(pid, (None, None))
    if f:
        fill_anc(f, gen + 1, idx * 2, line, side_label, False)
    if m:
        fill_anc(m, gen + 1, idx * 2 + 1, line, side_label, True)

for s_idx, r_pid, s_line in SECTOR_ROOTS:
    side = 'George’s' if s_idx < 2 else 'Annie’s'
    fill_anc(r_pid, 1, s_idx, s_line, side, s_idx in (1, 3))

LINE_OF['PER-0023'] = 'scott'
REL_LABEL['PER-0023'] = 'Alternate recorded father of Henry Scott (DSP-0004)'

LINE_OF['PER-0086'] = 'cassidy'
REL_LABEL['PER-0086'] = 'Possible father of Ellen Cassidy · George’s great-grandfather (Cassidy line)'

# Descendants tree for the toggleable Bottom 50% (bottom 180°) of the Fan Chart
DESCENDANTS = [
    {'id': 'PER-0028', 'name': 'Delores Glory de Courcey', 'short': 'Delores Glory', 'lifespan': '1936 – 2025', 'spouse': 'Leo James Mason (m. 1958)', 'avatar': 'assets/photos/avatars/PER-0028.jpg',
     'children': [
        {'id': 'REF-017', 'name': 'Lisa', 'short': 'Lisa', 'lifespan': '', 'living': True,
         'children': [
            {'id': 'REF-019', 'name': 'Lucy', 'short': 'Lucy', 'lifespan': '', 'living': True}
         ],
        },
        {'id': 'REF-020', 'name': 'Brett', 'short': 'Brett', 'lifespan': '', 'living': True,
         'stepchildren': [
            {'id': 'REF-022', 'name': 'Spencer', 'short': 'Spencer', 'lifespan': '', 'living': True, 'step': True}
         ],
        }
     ],
    },
    {'id': 'PER-0026', 'name': 'Anne Louise DeCourcey', 'short': 'Anne Louise', 'lifespan': '1938 – 2026', 'spouse': 'Dean Reed Heaton (m. 1957)', 'avatar': 'assets/photos/avatars/PER-0026.jpg',
     'children': [
        {'id': 'REF-024', 'name': 'James', 'short': 'James', 'lifespan': '', 'living': True, 'avatar': 'assets/photos/living/james.jpg'},
        {'id': 'REF-025', 'name': 'John', 'short': 'John', 'lifespan': '', 'living': True, 'avatar': 'assets/photos/living/john.jpg',
         'spouse': 'June', 'spouse_id': 'REF-026', 'spouse_avatar': 'assets/photos/living/june.jpg',
         'children': [
            {'id': 'REF-027', 'name': 'Melissa', 'short': 'Melissa', 'lifespan': '', 'living': True}
         ],
        },
        {'id': 'PER-0030', 'name': 'Michael Lindsay Heaton', 'short': 'Michael Heaton', 'lifespan': '1961 – 2020'},
        {'id': 'REF-028', 'name': 'Leslie', 'short': 'Leslie', 'lifespan': '', 'living': True, 'avatar': 'assets/photos/living/leslie.jpg'}
     ],
    },
    {'id': 'PER-0031', 'name': 'Cheryl', 'short': 'Cheryl', 'lifespan': '', 'living': True,
     'children': [
        {'id': 'REF-029', 'name': 'Anya', 'short': 'Anya', 'lifespan': '', 'living': True},
        {'id': 'REF-031', 'name': 'Ema', 'short': 'Ema', 'lifespan': '', 'living': True}
     ],
     'stepchildren': [
        {'id': 'REF-032', 'name': 'Simon', 'short': 'Simon', 'lifespan': '', 'living': True, 'step': True,
         'children': [
            {'id': 'REF-034', 'name': 'Lachlan', 'short': 'Lachlan', 'lifespan': '', 'living': True},
            {'id': 'REF-035', 'name': 'Kalea', 'short': 'Kalea', 'lifespan': '', 'living': True}
         ],
        },
        {'id': 'REF-036', 'name': 'Michael', 'short': 'Michael', 'lifespan': '', 'living': True, 'step': True,
         'children': [
            {'id': 'REF-038', 'name': 'Jessie', 'short': 'Jessie', 'lifespan': '', 'living': True},
            {'id': 'REF-039', 'name': 'Ruby', 'short': 'Ruby', 'lifespan': '', 'living': True}
         ],
        }
     ],
    },
    {'id': 'PER-0032', 'name': 'Ian', 'short': 'Ian', 'lifespan': '', 'living': True,
     'children': [
        {'id': 'REF-040', 'name': 'Andrew', 'short': 'Andrew', 'lifespan': '', 'living': True,
         'children': [
            {'id': 'REF-042', 'name': 'Isabella', 'short': 'Isabella', 'lifespan': '', 'living': True},
            {'id': 'REF-043', 'name': 'Mia', 'short': 'Mia', 'lifespan': '', 'living': True}
         ],
        },
        {'id': 'REF-044', 'name': 'James', 'short': 'James', 'lifespan': '', 'living': True,
         'children': [
            {'id': 'REF-046', 'name': 'Leo', 'short': 'Leo', 'lifespan': '', 'living': True},
            {'id': 'REF-047', 'name': 'Lucille', 'short': 'Lucille', 'lifespan': '', 'living': True}
         ],
        },
        {'id': 'REF-048', 'name': 'Warren', 'short': 'Warren', 'lifespan': '', 'living': True,
         'children': [
            {'id': 'REF-050', 'name': 'Macy', 'short': 'Macy', 'lifespan': '', 'living': True},
            {'id': 'REF-051', 'name': 'Kyle', 'short': 'Kyle', 'lifespan': '', 'living': True}
         ],
        }
     ],
    },
    {'id': 'PER-0033', 'name': 'Susan', 'short': 'Susan', 'lifespan': '', 'living': True,
     'children': [
        {'id': 'REF-052', 'name': 'Aaron', 'short': 'Aaron', 'lifespan': '', 'living': True},
        {'id': 'REF-054', 'name': 'Kristin', 'short': 'Kristin', 'lifespan': '', 'living': True,
         'children': [
            {'id': 'REF-056', 'name': 'Kitty', 'short': 'Kitty', 'lifespan': '', 'living': True},
            {'id': 'REF-057', 'name': 'Angus', 'short': 'Angus', 'lifespan': '', 'living': True}
         ],
        }
     ],
    },
    {'id': 'PER-0034', 'name': 'Phillip', 'short': 'Phillip', 'lifespan': '', 'living': True,
     'children': [
        {'id': 'REF-058', 'name': 'Audra', 'short': 'Audra', 'lifespan': '', 'living': True,
         'children': [
            {'id': 'REF-060', 'name': 'Henry', 'short': 'Henry', 'lifespan': '', 'living': True},
            {'id': 'REF-061', 'name': 'Alice', 'short': 'Alice', 'lifespan': '', 'living': True}
         ],
        }
     ],
    },
]

# STRICT DIRECT-BLOODLINE PLACES ONLY (no Kanchanaburi/Thailand, no Tully, no Vancouver)
PLACES = {
    'courcy': {'name': 'Courcy, Normandy', 'region': 'Calvados, France (Name History Only)', 'lat': 48.969, 'lng': -0.015, 'tag': 'name-history',
               'blurb': 'Medieval village near Falaise where the Norman surname “de Courcy” originated before 1066. Included strictly as surname etymology — no genealogical bridge connects our line here.'},
    'carrickfergus': {'name': 'Carrickfergus Castle', 'region': 'Co. Antrim, Northern Ireland (Name History Only)', 'lat': 54.713, 'lng': -5.806, 'tag': 'name-history',
                      'blurb': 'Begun c. 1177 by Anglo-Norman knight John de Courcy. Name history only — descent from the Ulster / Barons Kingsale line is unproven.'},
    'ringrone': {'name': 'Ringrone & Co. Cork', 'region': 'County Cork, Ireland', 'lat': 51.676, 'lng': -8.548, 'tag': 'origin',
                 'blurb': 'Farthest geographic lead on our de Courcey line: 1871 workhouse census lists Edward De Corsey Sr (80) & Margaret (70) born in Cork; Ringrone Catholic parish records a candidate marriage “Ned Courcey × Margaret Connell” (Feb 1820).'},
    'cork': {'name': 'Cork Harbour', 'region': 'County Cork, Ireland', 'lat': 51.850, 'lng': -8.294, 'tag': 'port',
             'blurb': 'Departure port of the convict transport Margaret (1) on 24 January 1837 carrying Kilkenny-born Mary Lahy and her free daughter Ellen Bowen.'},
    'kilkenny': {'name': 'Kilkenny & Johnswell', 'region': 'County Kilkenny, Ireland', 'lat': 52.654, 'lng': -7.245, 'tag': 'origin',
                 'blurb': 'Home of small farmers Martin Lahy & Bridget Kain (Johnswell, 1833 tithe), their daughter Mary Lahy (bap. 12 Mar 1793, St John\'s), and stonemason Cornelius Bowe. Daughter Ellen was baptised on Christmas Day 1823; Mary and three of her children were tried at Kilkenny Assizes on 17 July 1836.'},
    'thomastown': {'name': 'Thomastown & Bishopslough', 'region': 'County Kilkenny, Ireland', 'lat': 52.523, 'lng': -7.148, 'tag': 'origin',
                   'blurb': 'St John\'s parish (Johnswell) and the surrounding Thomastown RC registers — home of the Lahy/Bowe/Cain cluster. NLI Maritime numerique images: St John\'s p. 91 (Ellen Bowe bap. 25 Dec 1823, sponsors Michael Lahy & Mary Sullivan); Thomastown p. 57 (Patrick Lahy bap. 17 Feb 1788, parents Martin Lahy & Bridget Cain of Bishopslough). Audit of pp. 370–375 (1786–1789) found no Martin Lahy / Bridget Cain marriage — estimated window ~1782–1787. Bishopslough (Bishopss Lough, ~5 miles S of Thomastown) identified as the family townland. The 1766 Religious Census page 2 is still unavailable.'},
    'limehouse': {'name': 'Limehouse, East London', 'region': 'Stepney, Middlesex, England', 'lat': 51.512, 'lng': -0.036, 'tag': 'origin',
                  'blurb': 'Thames docklands anchor of the de Courcey family: Gloucester Place (1861 census) and ED 12 (1871 census), where Edward D. and (Richard) Edward de Courcey lived before Queensland.'},
    'bromley-by-bow': {'name': 'Bromley-by-Bow / Poplar', 'region': 'East London, England', 'lat': 51.525, 'lng': -0.014, 'tag': 'origin',
                       'blurb': 'Poplar Union Workhouse (1871 census) records Edward De Corsey (80, corn porter, b. Cork) and Margaret (70, b. Cork); GRO death Dec 1874 aged 83.'},
    'finchampstead': {'name': 'Finchampstead', 'region': 'Berkshire, England', 'lat': 51.367, 'lng': -0.858, 'tag': 'origin',
                      'blurb': 'Berkshire roots of Police Constable Silas Alloway (1804–1874), father of Queensland immigrant Reuben Henry Alloway.'},
    'chatham': {'name': 'Chatham & Brompton', 'region': 'Kent, England', 'lat': 51.380, 'lng': 0.528, 'tag': 'origin',
                'blurb': 'Naval dockyard town where Reuben Henry Alloway and Alice Mary Ann Newnham grew up and married at St John’s Church on 6 August 1865 — four months before landing in Brisbane.'},
    'bermondsey': {'name': 'Bermondsey, London', 'region': 'Surrey / London, England', 'lat': 51.498, 'lng': -0.064, 'tag': 'origin',
                   'blurb': 'St Mary Magdalene, Bermondsey — marriage of Robert Newnham and Sarah Grensted (5 August 1799), candidate ancestors of Alice Newnham.'},
    'cudham': {'name': 'Cudham & Orpington', 'region': 'Kent, England', 'lat': 51.320, 'lng': 0.075, 'tag': 'origin',
               'blurb': 'Kentish paper-mill countryside of Thomas Beadle, Hannah Hall, and daughter Fanny Beadle (born 1846; later sailed on the barque Sepia).'},
    'berkhamsted': {'name': 'Aldbury & Berkhamsted', 'region': 'Hertfordshire, England', 'lat': 51.761, 'lng': -0.564, 'tag': 'origin',
                    'blurb': 'Hertfordshire home of candidate parents John Scott (bap. 1813 Aldbury) and Rebecca Parkins (m. 1832 Aldbury); son Henry Scott baptised at St Peter’s, Berkhamsted (6 Aug 1843).'},
    'pontypool': {'name': 'Pontypool, Trevethin', 'region': 'Monmouthshire, Wales', 'lat': 51.703, 'lng': -3.041, 'tag': 'origin',
                  'blurb': 'Coal-and-iron valley where Henry Scott worked as a steam-furnace “Fireman” on Cwmffrwdoer Road (1871 Wales Census) with Fanny Beadle before emigrating on the Sepia.'},
    'lancashire': {'name': 'Liverpool & Lancashire', 'region': 'Lancashire, England', 'lat': 53.408, 'lng': -2.992, 'tag': 'origin',
                   'blurb': 'Native county of shoemaker John Jackson (born c. 1815), transported to Sydney in 1835.'},
    'molesey': {'name': 'West Molesey & Surrey', 'region': 'Surrey, England', 'lat': 51.401, 'lng': -0.371, 'tag': 'origin',
                'blurb': 'Scene of John Jackson’s June 1834 reticule theft and 1 July 1834 Surrey Quarter Sessions conviction (7 years’ transportation).'},
    'uckermark': {'name': 'Uckermark (Gerswalde · Briest · Melzow · Fergitz)', 'region': 'Brandenburg, Germany', 'lat': 53.083, 'lng': 13.783, 'tag': 'origin',
                  'blurb': 'Prussian Uckermark — home parishes of the Strasburg and Nitz families: Briest (Christian Friedrich b. 11 Sep 1820, BLHA 5KB 55), Melzow (parents married April 1820; Johann Georg Friedrich b. 1798; Christian Strasburg d. 13 May 1822; widow d. 2 May 1834 — BLHA 5KB 112) and Fergitz, Templin (Dorothee Sophie Nitz b. 13 Apr 1811; her mother d. 7 May 1859; Johann Georg Friedrich d. 1855; Marie d. 1861 — BLHA 5KB 1027; her father’s death year c. 1814 vs c. 1880 is disputed, DSP-0013). Christian Friedrich is “Arbeitsmann zu Neuhof” in 1861 (Warnitz 5KB 154 godparents “Jungfr. Marie & Charl. Straßburg” of Neuhof, May 1861). Son Wilhelm said born at Gerswalde, Kreis Templin (“Greswade, Timplin”); last residence before leaving was Neuhof, Preußen (Hamburg list). The family sailed on the Johan Caesar (Hamburg 7 Nov 1863) and reached Moreton Bay 25 Apr 1864.'},
    'hamburg': {'name': 'Hamburg Harbour', 'region': 'Free and Hanseatic City of Hamburg, Germany', 'lat': 53.551, 'lng': 9.994, 'tag': 'port',
                'blurb': 'Departure port of the Prussian barque Johan Caesar (Godeffroy Line, Capt. J. H. Falck), which sailed 7 November 1863 via Cowes with 231 German emigrants — carrying Christian Strasbourg, Dorothea (Nitz), and four children from Neuhof in the Uckermark to Queensland.'},
    'sydney': {'name': 'Sydney (Port Jackson)', 'region': 'New South Wales, Australia', 'lat': -33.868, 'lng': 151.209, 'tag': 'australia',
               'blurb': 'Landing port of convict ships Mary Anne (6 Jul 1835, John Jackson) and Margaret (30 May 1837, Mary Lahy & Ellen Bowen). John and Ellen married at St Philip’s Church on Boxing Day 1843.'},
    'parramatta': {'name': 'Parramatta', 'region': 'New South Wales, Australia', 'lat': -33.815, 'lng': 151.001, 'tag': 'australia',
                   'blurb': 'Site of Mary Lahy’s 1838 marriage to William Bodely after arriving on the Margaret.'},
    'brisbane': {'name': 'Brisbane & Moreton Bay', 'region': 'Queensland, Australia', 'lat': -27.470, 'lng': 153.026, 'tag': 'australia',
                 'blurb': 'Landing port of both the Prussian barque Johan Caesar (25 Apr 1864, Strasburg & Nitz family, land order no. 195) and the Queen of the South (8 Dec 1865, Reuben & Alice Alloway). Ellen Bowen died here (1881); George Phillip de Courcey & Annie Alloway spent their later decades in Brisbane/Carindale (d. 1998 & 2000).'},
    'dunwich': {'name': 'Dunwich (North Stradbroke Island)', 'region': 'Moreton Bay, Queensland, Australia', 'lat': -27.498, 'lng': 153.404, 'tag': 'australia',
                'blurb': 'Dunwich Benevolent Asylum — where Kilkenny convict Mary Lahy was admitted on 24 January 1884 (folio 182, naming parents Martin Leahey, farmer, and Bridget Kain) and died three days later on 27 January 1884 as “Mary Scott”, permanently settling the 1862 vs 1884 dispute (DSP-0005).'},
    'banana': {'name': 'Banana', 'region': 'Central Queensland, Australia', 'lat': -24.471, 'lng': 150.128, 'tag': 'australia',
               'blurb': 'Pastoral township where Silas Charles Alloway was born on 12 November 1868 to Reuben and Alice Alloway.'},
    'comet': {'name': 'Comet', 'region': 'Central Queensland, Australia', 'lat': -23.606, 'lng': 148.550, 'tag': 'australia',
              'blurb': 'Railway settlement where Silas Charles Alloway married Emma Jane Scott on 4 September 1896 — eleven months after Emma’s widowed mother Fanny married Silas’s brother Henry.'},
    'springsure': {'name': 'Springsure', 'region': 'Central Queensland, Australia', 'lat': -24.115, 'lng': 148.087, 'tag': 'australia',
                   'blurb': 'Birthplace of Mabel Maud Strasburg on 5 February 1878 (1878/C/4905) — bridging the Uckermark German and convict lines into the de Courceys.'},
    'rockhampton': {'name': 'Rockhampton & Keppel Bay', 'region': 'Central Queensland, Australia', 'lat': -23.379, 'lng': 150.510, 'tag': 'australia',
                    'blurb': 'Landing port of the barque Sepia (18 Jun 1875, Henry & Fanny Scott — 267 embarked, 269 landed); home and burial place of John Jackson (1868), Dorothea (Nitz) Strasburg (1870), Christian F. W. Strasburg (1878), and Mary Anne Jackson (1944).'},
    'muttaburra': {'name': 'Muttaburra', 'region': 'Central West Queensland, Australia', 'lat': -22.596, 'lng': 144.547, 'tag': 'australia',
                   'blurb': 'Outback heartland of the de Courceys: Edward de Courcey lived, was fined £1 (1889), and died here (1 Oct 1900); George Phillip de Courcey was born here on 4 May 1912.'},
    'winton': {'name': 'Winton', 'region': 'Central West Queensland, Australia', 'lat': -22.389, 'lng': 143.038, 'tag': 'australia',
               'blurb': 'Site of the 14 October 1914 pastoral land ballot where Silas Charles Alloway (alongside Frederick R. and Charles H. Alloway) was among 50 applicants for a 13,500-acre block.'},
    'goold-island': {'name': 'Goold Island (off Cardwell)', 'region': 'North Queensland, Australia', 'lat': -18.165, 'lng': 146.171, 'tag': 'australia',
                     'blurb': 'Tropical island leased by Mr H. Alloway and Hughenden watchmaker Schultz by Jan 1908 — bark thatched huts, tropical fruit, home-pressed tobacco, smoked fish, an 80-lb kingfish, and sheep struggling in the wet (described by “The Beachcomber” E. J. Banfield, Sep 1909). Which Alloway couple held it remains open (DSP-0015).'},
    'charters-towers': {'name': 'Charters Towers', 'region': 'North Queensland, Australia', 'lat': -20.077, 'lng': 146.261, 'tag': 'australia',
                        'blurb': 'Gold-rush city where Silas Charles Alloway (Annie’s father) died on 4 April 1940 (1940/C/1919) and is buried in Lynd Section 3.'},
    'hughenden': {'name': 'Hughenden', 'region': 'North West Queensland, Australia', 'lat': -20.845, 'lng': 144.200, 'tag': 'australia',
                  'blurb': 'Flinders River stronghold of the Alloways and Scotts: Mowbray St & “Flinders View”. Scene of the 1895 insolvency & Fanny Scott’s remarriage to Henry Newnham Alloway, Alice’s 1921 will (£296 estate), Reuben’s 1927 obituary (10 children, 40 grandchildren, 23 great-grandchildren), Annie Alloway’s birth (1916), and Fanny’s 1932 death nine weeks after her 1931 pension enquiry.'},
    'townsville': {'name': 'Townsville', 'region': 'North Queensland, Australia', 'lat': -19.259, 'lng': 146.817, 'tag': 'australia',
                   'blurb': 'Coastal port where Andrew Edward de Courcey (1931) and Mabel Maud Strasburg (1950) died; George Phillip de Courcey & Annie Alloway married (1936) and George enlisted during WWII.'},
}

# STRICT DIRECT-BLOODLINE EVENTS ONLY (zero siblings, zero Louise/descendants)
CURATED_EVENTS = [
    (1753, 'c. 1753–54', 'Origin', 'Christian Strasburg born in the Uckermark', 'Earliest documented ancestor in the archive: herdsman of the colonists at Melzow, Kreis Angermünde, Brandenburg. Age-calculated birth from his 13 May 1822 Melzow burial entry (aged 68½; BLHA Rep. 5KB 112 image 66 — Confirmed). Married Johanne Sabine Catharine Schön (c. 1766–1834).', 'uckermark', ['PER-0068', 'PER-0069'], 'Confirmed', ['SRC-0195'], True),
    (1778, '10 May 1778', 'Birth', 'Robert Newnham born', 'Earliest recorded birth on the Newnham/Alloway maternal branch (Kent).', 'chatham', ['PER-0055'], 'Possible', ['SRC-0151'], False),
    (1793, 'c. 1793', 'Origin', 'Edward De Courcy Sr born in Ireland', 'Farthest back the de Courcey paper trail currently reaches — Ireland (county unconfirmed; Ringrone, Co. Cork under review).', 'ringrone', ['PER-0047', 'PER-0050'], 'Possible', ['SRC-0134','SRC-0135'], True),
    (1793, '12 Mar 1793', 'Baptism', 'Mary Lahy baptised at St John’s, Kilkenny', 'Daughter of small farmers Martin Lahy and Bridget Kain of Johnswell, Co. Kilkenny (rootsireland.ie baptism index; corroborated by 1833 tithe and Mary’s 24 Jan 1884 Dunwich admission ledger naming “Martin Leahey, Farmer” and “Bridget Kain”). Later transported on the Margaret in 1837.', 'kilkenny', ['PER-0043', 'PER-0059', 'PER-0060'], 'Probable', ['SRC-0162', 'SRC-0163'], True),
    (1798, '9 Nov 1798', 'Birth', 'Johann Georg Friedrich Strasburg born at Melzow', 'Son of Christian Strasburg (shepherd for the colonists) and Johanne Sabine Catharine Schön; born 9 Nov, baptised Melzow 11 Nov 1798 (BLHA 5KB 112 image 15 — Confirmed). Married Marie Luise Schönebeck at Melzow 18 Apr 1820; died Fergitz 16 Mar 1855.', 'uckermark', ['PER-0066', 'PER-0068', 'PER-0069'], 'Confirmed', ['SRC-0195', 'SRC-0191'], True),
    (1799, '5 Aug 1799', 'Marriage', 'Robert Newnham marries Sarah Grensted', 'Married at St Mary Magdalene, Bermondsey, London.', 'bermondsey', ['PER-0055', 'PER-0056'], 'Possible', ['SRC-0151'], False),
    (1804, '1804', 'Birth', 'Silas Alloway born in Finchampstead', 'Future Berkshire police constable — father of Reuben Henry Alloway.', 'finchampstead', ['PER-0048', 'PER-0049'], 'Probable', ['SRC-0027'], False),
    (1811, '13 Apr 1811', 'Birth', 'Dorothee Sophie Nitz born at Fergitz', 'Daughter of Johann Christian Nitz and Dorothee Elisabeth Louise Reisener (compiled Geneanet tree — Possible; Fergitz register duplicates begin 1850). Her mother’s 1859 Fergitz death entry names a daughter as wife of thresher Strassburg at Neuhof (Probable link). Later wife of Christian Friedrich Strasburg (d. Rockhampton 6 Dec 1870 aged 59).', 'uckermark', ['PER-0012'], 'Possible', ['SRC-0191', 'SRC-0195'], False),
    (1813, '15 Sep 1813', 'Baptism', 'John Scott baptised at Aldbury', 'Candidate father of Henry Scott — baptised at St John the Baptist, Aldbury, Hertfordshire.', 'berkhamsted', ['PER-0058'], 'Probable', ['SRC-0104'], False),
    (1815, 'c. 1815', 'Birth', 'John Jackson born in Lancashire', 'Shoemaker by trade; native place recorded as Lancashire on his 1835 convict indent.', 'lancashire', ['PER-0013'], 'Confirmed', ['SRC-0083'], False),
    (1820, '6 Feb 1820', 'Marriage', 'Candidate Ringrone marriage: Ned Courcey × Margaret Connell', 'Catholic parish marriage at Ringrone, Co. Cork (NLI 04802/01) — matches our candidate couple before their move to Limehouse.', 'ringrone', ['PER-0047', 'PER-0050'], 'Possible', ['SRC-0134'], True),
    (1820, '18 Apr 1820', 'Marriage', 'Johann Georg Friedrich Strasburg marries Marie Luise Schönebeck at Melzow', 'Married at Melzow, Angermünde: BLHA 5KB 112 image 61 no. 3 — groom aged 21½, “only legitimate son of the herdsman Christian Strasburg”; bride Marie Schönebeck aged 22, eldest daughter of the late shepherd Schönebeck at Fredersdorf; margin day reads 16 or 18 April. Their eldest son Christian Friedrich emigrated to Queensland in 1864.', 'uckermark', ['PER-0066', 'PER-0067'], 'Confirmed', ['SRC-0195', 'SRC-0191'], False),
    (1820, '11 Sep 1820', 'Birth', 'Christian Friedrich Strasburg born at Briest', 'Born at Briest, Angermünde, Uckermark; baptised there 24 Sep 1820 (BLHA 5KB 55 image 103 no. 17 — father Johann Friedrich Strasburg, mother Marie Schönbeck, home Fredersdorf). In 1861 a labourer at Neuhof; arrived Queensland on the Johan Caesar (25 Apr 1864).', 'uckermark', ['PER-0011', 'PER-0066', 'PER-0067'], 'Confirmed', ['SRC-0195', 'SRC-0191', 'SRC-0183'], True),
    (1822, '13 May 1822', 'Death', 'Christian Strasburg dies at Melzow, aged 68½', 'Herdsman of the colonists; died of a stroke at 7 p.m. on 13 May 1822, buried 16 May, leaving a widow and 7 children, 4 still minors. Age-calculated birth about 1753–54 (BLHA 5KB 112 image 66) — not 1770/1778 as an Ancestry extract had it.', 'uckermark', ['PER-0068', 'PER-0066'], 'Confirmed', ['SRC-0195'], False),
    (1823, '25 Dec 1823', 'Baptism', 'Ellen Bowen baptised on Christmas Day', 'Baptised at St John’s, Kilkenny — daughter of stonemason Cornelius Bowe and Mary Lahy.', 'kilkenny', ['PER-0014', 'PER-0043', 'PER-0044'], 'Probable', ['SRC-0095'], False),
    (1827, 'c. 1827', 'Birth', 'Edward D. de Courcey born in Limehouse', 'Born in East London’s Thames docklands; became a labourer on Gloucester Place.', 'limehouse', ['PER-0003', 'PER-0047'], 'Probable', ['SRC-0008'], True),
    (1832, '13 Nov 1832', 'Marriage', 'John Scott marries Rebecca Parkins', 'Married at Aldbury, Hertfordshire — candidate parents of Henry Scott (DSP-0004).', 'berkhamsted', ['PER-0058', 'PER-0057'], 'Probable', ['SRC-0101'], False),
    (1834, '2 May 1834', 'Death', 'Johanne Sabine Catharine Strasburg née Schoen dies at Melzow', 'Widow of the herdsman Christian Strasburg “who died in 1822”; died of old age aged 67 years 6 months, buried 4 May; six adult children; age-calculated birth about 1766 (BLHA 5KB 112 image 160).', 'uckermark', ['PER-0069', 'PER-0066'], 'Confirmed', ['SRC-0195'], False),
    (1834, '1 Jul 1834', 'Conviction', 'John Jackson tried at Surrey Quarter Sessions', 'Convicted of stealing a reticule handbag at West Molesey (logged on indent as “robbing coach”) and sentenced to 7 years’ transportation.', 'molesey', ['PER-0013'], 'Confirmed', ['SRC-0081'], True),
    (1835, '6 Jul 1835', 'Voyage', 'Convict ship Mary Anne lands at Sydney', 'John Jackson arrives at Port Jackson (indent #243) after the ship collided with a coal brig in the Thames and weathered measles at sea.', 'sydney', ['PER-0013'], 'Confirmed', ['SRC-0081'], True),
    (1836, '17 Jul 1836', 'Conviction', 'Mary Lahy convicted at Kilkenny Assizes', 'Sentenced to 14 years’ transportation for receiving stolen wool at the same court session where three of her children were tried.', 'kilkenny', ['PER-0043'], 'Confirmed', ['SRC-0064'], True),
    (1837, '24 Jan 1837', 'Voyage', 'Convict ship Margaret sails from Cork', 'Mary Lahy boards at Cork Harbour with her 13-year-old free daughter Ellen Bowen; Surgeon Kelsall logs a harrowing crossing.', 'cork', ['PER-0043', 'PER-0014'], 'Confirmed', ['SRC-0063'], True),
    (1837, '30 May 1837', 'Arrival', 'Margaret arrives at Port Jackson', 'Mary Lahy and free daughter Ellen Bowen step ashore in New South Wales.', 'sydney', ['PER-0043', 'PER-0014'], 'Confirmed', ['SRC-0063'], False),
    (1838, '15 Jan 1838', 'Marriage', 'Mary Lahy marries William Bodely', 'Married at Parramatta, New South Wales.', 'parramatta', ['PER-0043'], 'Confirmed', ['SRC-0064'], False),
    (1843, '6 Aug 1843', 'Baptism', 'Henry Scott baptised at Berkhamsted', 'Baptised at St Peter’s, Berkhamsted, Hertfordshire (son of John Scott & Rebecca Parkins).', 'berkhamsted', ['PER-0019', 'PER-0058', 'PER-0057'], 'Probable', ['SRC-0102'], False),
    (1843, '26 Dec 1843', 'Marriage', 'John Jackson marries Ellen Bowen at St Philip’s', 'Newly freed convict shoemaker John Jackson marries Ellen Bowen in Sydney on Boxing Day 1843.', 'sydney', ['PER-0013', 'PER-0014'], 'Confirmed', ['SRC-0062'], True),
    (1844, '6 Oct 1844', 'Birth', 'Alice Mary Ann Newnham born in Chatham', 'Born at Ordnance Place, Chatham, Kent — daughter of Alfred Rinaldo Newnham and Mary Ann Done.', 'chatham', ['PER-0018', 'PER-0021', 'PER-0022'], 'Probable', ['SRC-0058'], False),
    (1845, '13 Jul 1845', 'Birth', 'Reuben Henry Alloway born in Chatham', 'Son of Berkshire police constable Silas Alloway and Jane Rammage.', 'chatham', ['PER-0017', 'PER-0048', 'PER-0049'], 'Probable', ['SRC-0039'], False),
    (1846, '10 Aug 1846', 'Birth', 'Fanny Beadle born in Kent', 'Daughter of Thomas Beadle and Hannah Hall of Cudham/Orpington, Kent.', 'cudham', ['PER-0020', 'PER-0024', 'PER-0025'], 'Probable', ['SRC-0060'], False),
    (1847, '1847', 'Birth', 'Christian F. W. Strasburg born at Gerswalde, Uckermark', 'Born at Gerswalde, Kreis Templin, Brandenburg (then the Uckermark) — recorded as “Greswade, Timplin” (FamilySearch), “Gerswald Brandenburg” (Genealogy Online) and “Greiswalde” (chart); son of Christian Strasbourg and Dorothea Netz.', 'uckermark', ['PER-0009', 'PER-0011', 'PER-0012'], 'Probable', ['SRC-0040', 'SRC-0183'], True),
    (1850, 'c. 1850', 'Birth', '(Richard) Edward de Courcey born in Limehouse', 'Aged 11 on the 1861 census; working as an errand boy in Limehouse, East London.', 'limehouse', ['PER-0001', 'PER-0003', 'PER-0004'], 'Probable', ['SRC-0008'], False),
    (1855, '16 Mar 1855', 'Death', 'Johann Georg Friedrich Strasburg dies at Fergitz', 'Labourer; died 16 Mar 1855, buried 18 Mar; widow Marie née Schönbeck; seven children named, eldest Christian Friedrich at Potzlow (BLHA 5KB 1027 image 26).', 'uckermark', ['PER-0066', 'PER-0011'], 'Confirmed', ['SRC-0195'], False),
    (1856, '23 Mar 1856', 'Birth', 'Mary Anne Jackson born', 'Daughter of John Jackson and Ellen Bowen — later marries Christian Strasburg at age 15.', 'sydney', ['PER-0010', 'PER-0013', 'PER-0014'], 'Probable', ['SRC-0053'], False),
    (1859, '7 May 1859', 'Death', 'Dorothea Elisabeth Louise Nitz née Reisener dies at Fergitz', 'Widow, aged 81 years 1 month; buried 10 May; her fourth surviving child is “the wife of thresher Strassburg at Neuhof” — first German record joining the Nitz and Strasburg families (Probable link to daughter Dorothea; her husband’s death year c. 1814 vs c. 1880 is DSP-0013).', 'uckermark', ['PER-0071', 'PER-0012'], 'Confirmed', ['SRC-0195'], True),
    (1861, '7 Apr 1861', 'Census', 'de Courcey household at Gloucester Place, Limehouse', 'Edward D. Decoursey (34, labourer), Ellen (30), and son Edward (11, errand boy) recorded in East London.', 'limehouse', ['PER-0003', 'PER-0004', 'PER-0001'], 'Confirmed', ['SRC-0008'], True),
    (1861, '11 Nov 1861', 'Death', 'Marie Strasburg née Schönbeck dies at Fergitz', 'Widow of Johann Georg Friedrich; the same seven children listed, Christian Friedrich now “Arbeitsmann zu Neuhof” (BLHA 5KB 1027 image 46); Warnitz baptisms that May name “Jungfr. Marie & Charl. Straßburg” of Neuhof as godparents.', 'uckermark', ['PER-0067', 'PER-0011'], 'Confirmed', ['SRC-0195'], False),
    (1863, '7 Nov 1863', 'Voyage', 'Strasburg family sails from Hamburg on the Johan Caesar', 'Prussian barque Johan Caesar (Godeffroy Line, Capt. J. H. Falck) departs Hamburg with 231 German emigrants, including Christian Strasbourg, Dorothea (Nitz), and four children (last residence Neuhof, Preußen).', 'hamburg', ['PER-0011', 'PER-0012', 'PER-0009'], 'Probable', ['SRC-0178', 'SRC-0193'], True),
    (1864, '25 Apr 1864', 'Arrival', 'Strasburg family lands at Moreton Bay on the Johan Caesar', 'Prussian barque Johan Caesar (Capt. J. H. Falck, Godeffroy Line) left Hamburg 7 Nov 1863 via Cowes with 231 Germans; the family — Christian, Dorothea, Caroline, Johanne, Marie and Wilhelm — takes land order no. 195 (15 Jun 1864, Heussler & Co.).', 'brisbane', ['PER-0011', 'PER-0012', 'PER-0009'], 'Probable', ['SRC-0177', 'SRC-0178', 'SRC-0181'], True),
    (1865, '6 Aug 1865', 'Marriage', 'Reuben Alloway marries Alice Newnham', 'Married at St John’s, Chatham, Kent — immediately before boarding the Queen of the South.', 'chatham', ['PER-0017', 'PER-0018'], 'Confirmed', ['SRC-0039'], False),
    (1865, '8 Dec 1865', 'Voyage', 'Queen of the South lands Alloways in Brisbane', 'Reuben listed as “Henry, 21” with Alice, 20, on assisted index p. 237; 98 days from London (1 Sep) with 9 deaths and 4 births at sea — permanently proving the Alloway line was NOT a convict line.', 'brisbane', ['PER-0017', 'PER-0018'], 'Confirmed', ['SRC-0041', 'SRC-0199', 'SRC-0200'], True),
    (1868, '8 Apr 1868', 'Death', 'John Jackson dies in Rockhampton', 'Former convict shoemaker & bullock driver dies of pleurisy aged 52; buried in the CoE section of Dawson Road Cemetery.', 'rockhampton', ['PER-0013'], 'Confirmed', ['SRC-0061'], False),
    (1868, '12 Nov 1868', 'Birth', 'Silas Charles Alloway born at Banana', 'Born in Banana, Central Queensland (reg. 1869/C/1) to Reuben and Alice Alloway.', 'banana', ['PER-0015', 'PER-0017', 'PER-0018'], 'Confirmed', ['SRC-0055'], False),
    (1870, '6 Dec 1870', 'Death', 'Dorothea (Netz) Strasburg dies at Rockhampton', 'Died 6 Dec 1870 (1870/C/948), aged 49; buried South Rockhampton Cemetery 7 Dec 1870, Methodist section 5 no. 79.', 'rockhampton', ['PER-0012', 'PER-0011'], 'Probable', ['SRC-0179', 'SRC-0180'], True),
    (1871, '2 Apr 1871', 'Census', 'Edward De Corsey (80, b. Cork) in Poplar Workhouse', 'Probable match for Edward De Courcy Sr & Margaret (70, b. Cork) in Bromley-by-Bow workhouse.', 'bromley-by-bow', ['PER-0047', 'PER-0050'], 'Probable', ['SRC-0146'], False),
    (1871, '3 Apr 1871', 'Census', 'Henry Scott “Fireman” in Pontypool, Wales', 'Henry Scott stokes steam-engine furnaces on Cwmffrwdoer Road with Fanny Beadle.', 'pontypool', ['PER-0019', 'PER-0020'], 'Confirmed', ['SRC-0080'], False),
    (1871, '24 Jun 1871', 'Marriage', 'Christian Strasburg marries Mary Anne Jackson', 'Uckermark-born immigrant marries 15-year-old daughter of convicts in Queensland (1871/C/498).', 'rockhampton', ['PER-0009', 'PER-0010'], 'Confirmed', ['SRC-0051'], True),
    (1875, '18 Jun 1875', 'Voyage', 'Barque Sepia lands Scott family in Rockhampton', 'Left London 23 Jan via Queenstown; 267 embarked, 269 landed; 4 births at sea (one christened “Sarah Sepia”), a girl of 5 and a man of 28 died; the Scotts travelled free as one of 20 married couples aboard.', 'rockhampton', ['PER-0019', 'PER-0020'], 'Confirmed', ['SRC-0066', 'SRC-0080', 'SRC-0202'], True),
    (1878, '5 Feb 1878', 'Birth', 'Mabel Maud Strasburg born at Springsure', 'Registered 1878/C/4905; her father Christian dies just six months later.', 'springsure', ['PER-0008', 'PER-0009', 'PER-0010'], 'Confirmed', ['SRC-0050'], False),
    (1878, '1 Aug 1878', 'Death', 'Christian Strasburg dies in Rockhampton', 'Wood sorter dies aged 30 (1878/C/2766), naming parents Christian Strasbourg and Dorothea Netz.', 'rockhampton', ['PER-0009', 'PER-0011', 'PER-0012'], 'Confirmed', ['SRC-0052'], False),
    (1878, '2 Aug 1878', 'Burial', 'Christian Strasburg buried at South Rockhampton', 'Buried 2 Aug 1878, aged 30, wood sorter — South Rockhampton Cemetery burial index.', 'rockhampton', ['PER-0009'], 'Confirmed', ['SRC-0180'], False),
    (1879, '22 Jan 1879', 'Birth', 'Emma Jane Scott born in Queensland', 'Daughter of Henry Scott and Fanny Beadle (1879/C/5234).', 'rockhampton', ['PER-0016', 'PER-0019', 'PER-0020'], 'Confirmed', ['SRC-0057'], False),
    (1880, '4 Feb 1880', 'Birth', 'Andrew Edward de Courcey born in Queensland', 'First confirmed Queensland record for the de Courcey line (1880/C/6097; mother logged as Ellen Cassidy).', 'muttaburra', ['PER-0005', 'PER-0001', 'PER-0002'], 'Confirmed', ['SRC-0002'], True),
    (1881, '14 Oct 1881', 'Death', 'Ellen Bowen dies in Brisbane', 'Widow of John Jackson; buried in the Roman Catholic section of Rockhampton Cemetery.', 'brisbane', ['PER-0014'], 'Confirmed', ['SRC-0063'], False),
    (1884, '27 Jan 1884', 'Death', 'Mary Lahy dies at Dunwich Benevolent Asylum (“Mary Scott”)', 'Admitted 24 Jan 1884 (folio 182 — naming parents Martin Leahey, farmer, and Bridget Kain of Kilkenny, ship Margaret, daughter Ellen Jackson) and died 27 Jan 1884 aged 90 (self-reported 100), buried 28 Jan. Permanently settles the 1862 vs 1884 dispute (DSP-0005 closed; the 1862 death was Ellen Lahy of Berrima).', 'dunwich', ['PER-0043', 'PER-0059', 'PER-0060'], 'Confirmed', ['SRC-0162', 'SRC-0164'], True),
    (1886, '21 Jan 1886', 'Death', 'Ellen de Courcey dies in Queensland', 'Registered 1886/C/2640; her dual surnames (Cassidy vs Griffith) remain open dispute DSP-0001.', 'muttaburra', ['PER-0002', 'PER-0001'], 'Confirmed', ['SRC-0004'], False),
    (1889, '24 Sep 1889', 'Court', 'Edward de Courcey fined £1 at Muttaburra', 'Western Champion reports Edward summoned for malicious damage to Government property.', 'muttaburra', ['PER-0001'], 'Confirmed', ['SRC-0015'], False),
    (1895, '25 Sep 1895', 'Court', 'Reuben Henry Alloway declared insolvent at Hughenden', 'Supreme Court declared “H. R. Alloway, carpenter of Hughenden” insolvent — initials fit Reuben with his names reversed (Probable).', 'hughenden', ['PER-0017'], 'Probable', ['SRC-0206'], False),
    (1895, '15 Oct 1895', 'Marriage', 'Mother & daughter marry brothers: Fanny Scott × Henry Newnham Alloway', 'Widowed Fanny (Beadle) Scott (49) marries Henry Newnham Alloway (28) at Hughenden (1895/C/1192); eleven months later her 17-year-old daughter Emma Jane Scott marries Henry’s brother Silas Charles Alloway!', 'hughenden', ['PER-0020'], 'Confirmed', ['SRC-0198'], True),
    (1896, '4 Sep 1896', 'Marriage', 'Silas Alloway marries Emma Jane Scott at Comet', 'Joins the Alloway and Scott assisted-immigrant lines (1896/C/881), eleven months after Emma’s mother Fanny married Silas’s elder brother Henry.', 'comet', ['PER-0015', 'PER-0016'], 'Confirmed', ['SRC-0054'], False),
    (1900, '1 Oct 1900', 'Death', '(Richard) Edward de Courcey dies at Muttaburra', 'Death registration 1900/C/94 names father “Edward de Courcey”; buried at Muttaburra Cemetery.', 'muttaburra', ['PER-0001'], 'Confirmed', ['SRC-0001'], False),
    (1901, '8 Mar 1901', 'Marriage', 'Andrew de Courcey marries Mabel Strasburg', 'Unites the Limehouse de Courcey line with the Uckermark Strasburg & convict Jackson–Lahy lines (1901/C/6).', 'muttaburra', ['PER-0005', 'PER-0008'], 'Confirmed', ['SRC-0049'], True),
    (1908, '31 Jan 1908', 'Settlement', 'Tropical island sheep farm: H. Alloway & Schultz lease Goold Island', 'Mr H. Alloway and Hughenden watchmaker Schultz leased Goold Island off Cardwell — bark thatched huts, tropical fruit, home-pressed tobacco, smoked fish, an 80-lb kingfish, and sheep struggling in the wet (E. J. Banfield, 1909). Which Alloway couple held it (Reuben & Alice vs Henry Newnham & Fanny) stays open (DSP-0015).', 'goold-island', ['PER-0017', 'PER-0018'], 'Possible', ['SRC-0207', 'SRC-0208', 'SRC-0209'], True),
    (1912, '4 May 1912', 'Birth', 'George Phillip de Courcey born at Muttaburra', 'Born at a cottage on Muttaburra Reserve (1912/C/92) — future WWII veteran and Ford Queensland tractor manager.', 'muttaburra', ['PER-0006', 'PER-0005', 'PER-0008'], 'Confirmed', ['SRC-0020', 'SRC-0026'], True),
    (1914, '14 Oct 1914', 'Land', 'Silas Charles Alloway enters the 50-applicant Winton land ballot', 'One of 50 applicants for a 13,500-acre pastoral block near Winton; did not win it (Northern Miner, 14 Oct 1914). Frederick R. and Charles H. Alloway also applied.', 'winton', ['PER-0015'], 'Confirmed', ['SRC-0211'], False),
    (1916, '9 Jan 1916', 'Birth', 'Annie Alloway born at Hughenden', 'Born at Hughenden (1916/C/147), where she later lived at “Flinders View”.', 'hughenden', ['PER-0007', 'PER-0015', 'PER-0016'], 'Confirmed', ['SRC-0045'], True),
    (1920, '6 Dec 1920', 'Death', 'Alice Mary Ann Alloway dies at Hughenden', 'Aged 76 (1920/C/4518); buried Hughenden Cemetery.', 'hughenden', ['PER-0018'], 'Confirmed', ['SRC-0058'], False),
    (1921, '1 Apr 1921', 'Probate', 'Alice Mary Ann Alloway’s will proved at Hughenden', 'Left land worth about £240 and other property about £56; son William Alloway executor (Townsville Daily Bulletin, 1 Apr 1921).', 'hughenden', ['PER-0018'], 'Confirmed', ['SRC-0204'], False),
    (1927, '11 Mar 1927', 'Death', 'Reuben Henry Alloway dies at Hughenden', 'Died aged 81 after 61 years in Queensland (1927/C/529; correcting online trees’ “11 April”); obituary (Townsville Daily Bulletin, 23 Mar 1927) records seven sons, three daughters, 40 grandchildren and 23 great-grandchildren.', 'hughenden', ['PER-0017'], 'Confirmed', ['SRC-0048', 'SRC-0203'], False),
    (1931, '3 May 1931', 'Death', 'Andrew Edward de Courcey dies in Townsville', 'Funeral from St Joseph’s Church, The Strand; buried Belgian Gardens Cemetery.', 'townsville', ['PER-0005'], 'Confirmed', ['SRC-0032'], False),
    (1931, '3 Nov 1931', 'Annotation', '“Pension Enquiry 3.11.31” added beside Fanny on the 1875 Sepia list', 'An official clerk pencilled “Pension Enquiry 3.11.31” beside Fanny (Beadle) Scott’s name on the 56-year-old Sepia register — three weeks after her 85th birthday and just nine weeks before her death.', 'hughenden', ['PER-0020'], 'Confirmed', ['SRC-0117'], True),
    (1932, '8 Jan 1932', 'Death', 'Fanny (Beadle) Alloway dies at Hughenden', 'Aged 85 (1932/C/468); remembered on Hughenden plot 1341 under both surnames.', 'hughenden', ['PER-0020'], 'Confirmed', ['SRC-0060'], False),
    (1935, '20 Nov 1935', 'Death', 'Emma Jane Alloway dies at Hughenden', 'Registered 1935/C/5006; lived on New Cardross St, Hughenden.', 'hughenden', ['PER-0016'], 'Confirmed', ['SRC-0046'], False),
    (1936, '30 May 1936', 'Marriage', 'The Convergence: George de Courcey × Annie Alloway', 'All four lines — East London/Irish de Courcey, Uckermark German Strasburg & convict Jackson/Lahy, Berkshire/Kent Alloway, and Hertfordshire/Kent Scott — meet in one Queensland wedding (1936/C/2455).', 'townsville', ['PER-0006', 'PER-0007'], 'Confirmed', ['SRC-0047'], True),
    (1940, '4 Apr 1940', 'Death', 'Silas Charles Alloway dies at Charters Towers', 'Registered 1940/C/1919; buried Charters Towers Cemetery, Lynd Sec 3.', 'charters-towers', ['PER-0015'], 'Confirmed', ['SRC-0056'], False),
    (1940, '5 Aug 1940', 'WWII Service', 'George Phillip de Courcey enlists in Townsville', 'Served WWII under three service numbers (QX11458, QX49381 rising to A/WO1, RAAF 151388) despite two missing right-hand fingers.', 'townsville', ['PER-0006'], 'Confirmed', ['SRC-0069', 'SRC-0070'], True),
    (1944, '4 Feb 1944', 'Death', 'Mary Anne Jackson (Hayes) dies aged 87', 'Registered 1944/C/964, confirming parents John Jackson and Ellen Bowen.', 'rockhampton', ['PER-0010'], 'Confirmed', ['SRC-0053'], False),
    (1950, '6 Jul 1950', 'Death', 'Mabel Maud de Courcey dies in Townsville', 'Passed away suddenly at Townsville General Hospital.', 'townsville', ['PER-0008'], 'Confirmed', ['SRC-0033'], False),
    (1998, '17 Oct 1998', 'Death', 'George Phillip de Courcey passes away in Brisbane', 'Died aged 86; QSA probate file 1837/99.', 'brisbane', ['PER-0006'], 'Probable', ['SRC-0030'], False),
    (2000, '7 May 2000', 'Death', 'Annie (Alloway) de Courcey passes away in Carindale', 'Died aged 84; funeral notice in the Courier-Mail (11 May 2000).', 'brisbane', ['PER-0007'], 'Confirmed', ['SRC-0029'], False),
]

# Smooth ocean-only sea crossings
VOYAGES = [
    {
        'id': 'mary-anne', 'name': 'Mary Anne (4)', 'year': 1835, 'wave': 'convict', 'color': '#b84b36',
        'passengers': 'John Jackson (Convict, Indent #243)',
        'summary': 'Convict transport from the Thames to Port Jackson (arrived 6 Jul 1835). Collided with coal brig Eliza Ann before leaving the Thames.',
        'confidence': 'Confirmed', 'person_ids': ['PER-0013'],
        'coords': [[51.45, 0.74], [36.0, -14.0], [10.0, -25.0], [-20.0, -16.0], [-36.5, 19.0], [-40.0, 80.0], [-38.5, 151.8], [-33.87, 151.21]]
    },
    {
        'id': 'margaret', 'name': 'Margaret (1)', 'year': 1837, 'wave': 'convict', 'color': '#c96244',
        'passengers': 'Mary Lahy (Convict) & Ellen Bowen (Free, 13)',
        'summary': 'Female convict ship from Cork Harbour to Port Jackson (24 Jan – 30 May 1837). Surgeon Kelsall logged fever and 7 deaths at sea.',
        'confidence': 'Confirmed', 'person_ids': ['PER-0043', 'PER-0014'],
        'coords': [[51.85, -8.29], [34.0, -17.0], [6.0, -26.0], [-24.0, -18.0], [-37.5, 20.5], [-41.5, 84.0], [-39.0, 152.2], [-33.87, 151.21]]
    },
    {
        'id': 'johan-caesar', 'name': 'Johan Caesar', 'year': 1864, 'wave': 'land order', 'color': '#9a6bb0',
        'passengers': 'Christian Strasbourg, Dorothea (Netz) and four children (Caroline, Johanne, Marie, Wilhelm)',
        'summary': 'Prussian barque (Godeffroy Line, Capt. J. H. Falck) from Hamburg 7 Nov 1863, via Cowes, to Moreton Bay 25 Apr 1864 with 231 Germans; the family took land order no. 195 on 15 Jun 1864.',
        'confidence': 'Probable', 'person_ids': ['PER-0011', 'PER-0012', 'PER-0009'],
        'coords': [[53.55, 9.99], [54.0, 6.0], [53.4, 4.0], [51.4, 1.2], [50.76, -1.3], [43.0, -10.0], [35.0, -12.0], [6.0, -25.0], [-20.0, -15.0], [-36.5, 19.0], [-40.0, 80.0], [-38.5, 152.5], [-27.47, 153.03]]
    },
    {
        'id': 'queen-of-the-south', 'name': 'Queen of the South', 'year': 1865, 'wave': 'assisted', 'color': '#2d7a6e',
        'passengers': 'Reuben Henry Alloway (“Henry, 21”) & Alice Newnham (20)',
        'summary': '98-day assisted crossing (1 Sep – 8 Dec 1865) aboard the former 1853 New Hampshire clipper Morning Light — hail and snow in the far south, 4 births and 9 deaths at sea. Proves the Alloways were free assisted settlers, NOT convicts.',
        'confidence': 'Confirmed', 'person_ids': ['PER-0017', 'PER-0018'],
        'coords': [[51.50, -0.04], [37.0, -13.0], [12.0, -23.0], [-18.0, -14.0], [-36.5, 19.0], [-40.0, 82.0], [-38.5, 152.5], [-27.47, 153.03]]
    },
    {
        'id': 'sepia', 'name': 'Barque Sepia', 'year': 1875, 'wave': 'assisted', 'color': '#49689a',
        'passengers': 'Henry Scott (29) & Fanny Beadle (28) with Francis (8) & William (6)',
        'summary': 'Free passages from London (23 Jan 1875) via Queenstown to Rockhampton (18 Jun 1875): 267 embarked, 269 landed (4 births incl. baby “Sarah Sepia”, 2 deaths). Clerk added “Pension Enquiry 3.11.31” beside Fanny’s name 9 weeks before her death at 85.',
        'confidence': 'Confirmed', 'person_ids': ['PER-0019', 'PER-0020'],
        'coords': [[51.50, -0.04], [35.0, -15.0], [8.0, -24.0], [-21.0, -15.0], [-37.2, 20.0], [-41.0, 85.0], [-37.5, 154.5], [-23.38, 150.51]]
    },
    {
        'id': 'decourcey', 'name': 'de Courcey Crossing (ship unfound)', 'year': 1879, 'wave': 'unrecorded', 'color': '#7c6b4b',
        'passengers': '(Richard) Edward de Courcey & Ellen',
        'summary': 'Left East London docklands (Limehouse) and reached Queensland before Andrew’s birth in Feb 1880; passenger manifest still unfound.',
        'confidence': 'Probable', 'person_ids': ['PER-0001', 'PER-0002', 'PER-0005'],
        'coords': [[51.51, -0.04], [43.5, -10.5], [36.0, -5.6], [35.8, 14.5], [31.2, 32.3], [27.5, 34.0], [12.5, 44.5], [6.0, 79.5], [-8.0, 108.0], [-10.5, 142.5], [-23.38, 150.51]]
    },
]

# STRICT DIRECT-BLOODLINE ARTIFACTS ONLY (no Redmond, no Anne Louise)
ARTIFACTS = [
    {
        'id': 'ART-01', 'kind': 'Portrait', 'date': 'c. 1940s', 'title': 'George Phillip de Courcey',
        'subtitle': 'Muttaburra-born WWII veteran (three enlistments) & Ford Queensland tractor manager',
        'image': 'assets/photos/PER-0006-portrait.jpg', 'thumb': 'assets/photos/PER-0006-medallion.jpg',
        'person_ids': ['PER-0006'], 'place_id': 'muttaburra', 'confidence': 'Confirmed',
        'summary': 'Studio portrait of George Phillip de Courcey (1912–1998). Born at a cottage on Muttaburra Reserve, he served WWII under three service numbers (Army QX11458, Army QX49381, RAAF 151388) despite missing two fingers on his right hand.',
        'highlights': [
            {'label': '4 May 1912 · Muttaburra Birth', 'detail': 'Queensland BDM 1912/C/92 confirms parents Andrew Courcey and Mabel Strasburg.'},
            {'label': '30 May 1936 · Central Union', 'detail': 'Married Annie Alloway (1936/C/2455), uniting all four British-Empire migration lines.'},
            {'label': '1965 · Ford Queensland', 'detail': 'Appointed Ford Motor Company’s Acting Branch Tractor & Implement Manager.'}
        ],
        'parsed_text': 'Subject: George Phillip de Courcey (PER-0006). Lifespan: 4 May 1912 – 17 Oct 1998. Service numbers: QX11458 (barman), QX49381 (clerk, A/WO1), RAAF 151388 (driver mechanic). Next of kin: Anne de Courcey.'
    },
    {
        'id': 'ART-02', 'kind': 'Portrait', 'date': 'c. 1930s–40s', 'title': 'Annie (Anne) Alloway',
        'subtitle': 'Born at Hughenden, Queensland (1916–2000)',
        'image': 'assets/photos/PER-0007.jpg', 'thumb': 'assets/photos/PER-0007-medallion.jpg',
        'person_ids': ['PER-0007'], 'place_id': 'hughenden', 'confidence': 'Confirmed',
        'summary': 'Studio portrait of Annie Alloway (9 Jan 1916 – 7 May 2000), daughter of Silas Charles Alloway and Emma Jane Scott — carrying both the 1865 Alloway and 1875 Scott assisted-immigrant lines.',
        'highlights': [
            {'label': '9 Jan 1916 · Hughenden Birth', 'detail': 'Qld BDM 1916/C/147 (clerk accidentally transcribed father Silas as “Lilas Charles Alloway”).'},
            {'label': '4 Jan 1932 · “Flinders View” Letter', 'detail': 'At 15, Annie wrote to the Townsville Daily Bulletin asking for pen-pals in England.'}
        ],
        'parsed_text': 'Subject: Annie (Anne) Alloway (PER-0007). Born 9 Jan 1916 Hughenden; married George Phillip de Courcey 30 May 1936; died 7 May 2000 Carindale, Brisbane (aged 84).'
    },
    {
        'id': 'ART-03', 'kind': 'Archival Record', 'date': '7 Apr 1861', 'title': '1861 Census: Gloucester Place, Limehouse',
        'subtitle': 'England & Wales Census · Piece 287, Folio 77 — the East London docklands anchor',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0003', 'PER-0004', 'PER-0001'], 'place_id': 'limehouse', 'confidence': 'Confirmed',
        'doc_lines': [
            'PARISH OF LIMEHOUSE ST ANNE · STEPNEY · FOLIO 287 / 77',
            'Residence: Gloucester Place, Line 4',
            'Edward D. Decoursey | Head | Mar | 34 | Labourer | b. Limehouse',
            'Ellen Decoursey | Wife | Mar | 30 | — | b. Limehouse',
            'Edward Decoursey | Son | — | 11 | Errand Boy | b. Limehouse',
            'Margaret (9) · Ellen (7) · William (4) · Mary (2) · John Ragan (Boarder, 24)'
        ],
        'summary': 'The primary anchor proving our Queensland de Courceys came from London’s Thames docklands — overturning the old handwritten chart’s “Papakura, New Zealand” myth.',
        'highlights': [
            {'label': 'Edward D. Decoursey (34, Labourer)', 'detail': 'Born c. 1827 Limehouse; widowed Ellen appears alone as head by 1871.'},
            {'label': 'Son Edward (11, Errand Boy)', 'detail': 'Matches (Richard) Edward de Courcey (PER-0001) before emigrating to Queensland.'},
            {'label': 'Boarder John Ragan (24)', 'detail': 'Clue behind Ellen’s unproven maiden surname Ragan (PER-0004).'}
        ],
        'parsed_text': '1861 England & Wales Census, Limehouse St Anne, Stepney (FamilySearch ARK 1:1:Q2ML-K18S, SRC-0008). Confirms multi-generation working-class roots in East London.'
    },
    {
        'id': 'ART-04', 'kind': 'Archival Record', 'date': '1835', 'title': 'Convict Indent #243: John Jackson',
        'subtitle': 'Ship Mary Anne (4) · Surrey Quarter Sessions (1 Jul 1834) · 7 Years’ Transportation',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0013'], 'place_id': 'sydney', 'confidence': 'Confirmed',
        'doc_lines': [
            'CONVICT INDENT NO. 243 / 35-2924 · SHIP MARY ANNE (4)',
            'Name: John Jackson | Trade: Shoemaker | Native Place: Lancashire',
            'Trial: Surrey Quarter Sessions, 1 Jul 1834 | Sentence: 7 Years',
            'Offence: “Robbing coach” (stole reticule handbag at West Molesey)',
            'Height: 5 ft 8¼ in | Religion: RC | Literacy: Reads & Writes',
            'Marks: Tattoo “1820”, seven dots & heart pierced with two darts on left arm'
        ],
        'summary': 'Detailed physical ledger for George Phillip’s maternal great-great-grandfather — proving convict ancestry sits strictly on the Jackson/Lahy line, not the Alloway line.',
        'highlights': [
            {'label': 'Tattoo “1820” & Pierced Heart', 'detail': 'Recorded in extraordinary detail on his inner left arm at arrival in Port Jackson.'},
            {'label': 'Certificate of Freedom 43/218', 'detail': 'Granted 7 Feb 1843; married Ellen Bowen on Boxing Day 1843 at St Philip’s, Sydney.'}
        ],
        'parsed_text': 'NSW Convict Indent 35-2924 / No. 243, ship Mary Anne (arrived 6 Jul 1835). Convicted Surrey Quarter Sessions 1 Jul 1834. Later drove bullock teams to Rockhampton (d. 1868).'
    },
    {
        'id': 'ART-05', 'kind': 'Archival Record', 'date': '8 Dec 1865', 'title': 'Queen of the South — Assisted Passage List',
        'subtitle': 'Queensland State Archives · Disproving the Alloway convict myth',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0017', 'PER-0018'], 'place_id': 'brisbane', 'confidence': 'Confirmed',
        'doc_lines': [
            'QUEENSLAND ASSISTED IMMIGRATION INDEX · BRISBANE (P. 237)',
            'Ship: Queen of the South (ex-1853 clipper Morning Light · 98 days, 1 Sep – 8 Dec 1865)',
            'ALLOWAY, Henry | Age 21 | Assisted Immigrant',
            'ALLOWAY, Alice | Age 20 | Assisted Immigrant',
            'Voyage: ~500 aboard (many navvies); hail & snow in far south; 4 births, 9 deaths',
            'Note: Married 6 Aug 1865 at St John’s, Chatham · Father Silas Alloway, Police Constable'
        ],
        'summary': 'Official Queensland assisted-passage entry for Reuben Henry Alloway and Alice Newnham — proving the Alloways arrived as free assisted settlers after a stormy 98-day passage.',
        'highlights': [
            {'label': 'Assisted Immigrants — NOT Convicts', 'detail': 'Reuben was the son of Berkshire police constable Silas Alloway & Jane Rammage, arriving 25 years after NSW transportation ended.'},
            {'label': 'Stormy 98-Day Crossing', 'detail': 'Married in Chatham on 6 Aug 1865 and sailed within four weeks; the ship hit hail and snow in the Southern Ocean with 9 deaths and 4 births at sea.'}
        ],
        'parsed_text': 'Queensland Assisted Immigration Index 1848–1912 (QSA / data.qld.gov.au, SRC-0041, SRC-0199, SRC-0200). ALLOWAY, Henry (21) & ALLOWAY, Alice (20), Queen of the South, arrived 8 Dec 1865.'
    },
    {
        'id': 'ART-06', 'kind': 'Archival Record', 'date': '18 Jun 1875', 'title': 'Barque Sepia — Rockhampton Passenger List',
        'subtitle': 'London (23 Jan) via Queenstown → Keppel Bay · Henry Scott & Fanny Beadle · “Pension Enquiry 3.11.31”',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0019', 'PER-0020'], 'place_id': 'rockhampton', 'confidence': 'Confirmed',
        'doc_lines': [
            'QUEENSLAND IMMIGRATION · ROCKHAMPTON · DR39531 P. 942, ROW 230',
            'Vessel: Barque Sepia · London 23 Jan via Queenstown → Rockhampton 18 Jun 1875',
            'SCOTT, Henry | Age 29 | Free Passage (ex-Steam Furnace Fireman, Pontypool)',
            'SCOTT, Fanny | Age 28 | née Beadle (Cudham, Kent) · Margin: “Pension Enquiry 3.11.31”',
            'Children accompanying: Francis (8) & William (6)',
            'Voyage tally: 267 embarked, 269 landed (4 births incl. “Sarah Sepia”, 2 deaths)'
        ],
        'summary': 'Queensland State Archives register DR39531 p. 942 recording the Scott family’s nearly five-month free passage — and a clerk’s poignant 1931 pension-enquiry annotation beside Fanny’s name nine weeks before her death at 85.',
        'highlights': [
            {'label': '267 Embarked, 269 Landed', 'detail': 'Four babies were born at sea (one christened “Sarah Sepia”) and two passengers died before reaching Keppel Bay.'},
            {'label': '“Pension Enquiry 3.11.31”', 'detail': 'Pencilled beside Fanny’s name 56 years after landing, three weeks past her 85th birthday and nine weeks before she died at Hughenden.'}
        ],
        'parsed_text': 'QSA Assisted Immigration Register ITM18477 / DR39531 p. 942, Barque Sepia, arrived Rockhampton 18 Jun 1875 (SRC-0066, SRC-0080, SRC-0117, SRC-0202).'
    },
    {
        'id': 'ART-07', 'kind': 'Archival Record', 'date': '1837', 'title': 'Surgeon’s Journal: Convict Ship Margaret (1)',
        'subtitle': 'Cork → Port Jackson (30 May 1837) · Mary Lahy & free daughter Ellen Bowen',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0043', 'PER-0014', 'PER-0059', 'PER-0060'], 'place_id': 'cork', 'confidence': 'Confirmed',
        'doc_lines': [
            'CONVICT TRANSPORT MARGARET (1) · SURGEON HENRY KELSALL',
            'Sailed: Cork Harbour, 24 Jan 1837 · Arrived: Sydney, 30 May 1837',
            'Convict: Mary Lahy (bap. 12 Mar 1793, Johnswell, Kilkenny · parents Martin Lahy & Bridget Kain)',
            'Trial: Kilkenny Assizes, 17 Jul 1836 · 14 Years (3 of her children tried at the same session)',
            'Accompanying Free Child: Ellen Bowen (aged 13, bap. 25 Dec 1823)',
            'Later life: Died 27 Jan 1884 at Dunwich Benevolent Asylum (“Mary Scott”, folio 182 — DSP-0005 closed)'
        ],
        'summary': 'Surgeon Henry Kelsall’s contemporary medical journal documenting the conditions Mary Lahy and young Ellen Bowen survived en route from Cork to Sydney — now linked forward to Mary’s 1884 Dunwich admission ledger naming her Kilkenny parents.',
        'highlights': [
            {'label': 'Mother & Free Child Together', 'detail': 'Ellen was never convicted — she crossed as a free 13-year-old so she would not be left behind in Kilkenny.'},
            {'label': '1862 vs 1884 Mystery — SOLVED (22 Dec 2026)', 'detail': 'The 1862 death was Ellen Lahy of Berrima; Mary Lahy died 27 Jan 1884 at Dunwich Benevolent Asylum (“Mary Scott”), and her admission ledger named parents Martin Leahey & Bridget Kain (DSP-0005 closed).'}
        ],
        'parsed_text': 'Convict Ship Margaret (1), departed Cork 24 Jan 1837, arrived Port Jackson 30 May 1837. Surgeon-Superintendent Henry Kelsall’s medical journal; Dunwich admission 24 Jan 1884 folio 182 (SRC-0162, SRC-0164).'
    },
    {
        'id': 'ART-08', 'kind': 'Portrait', 'date': 'c. 1900s', 'title': 'Mabel (Maud) Strasburg (1878–1950)',
        'subtitle': 'Antique cameo crop · Born Springsure · Bridge of the convict & de Courcey lines',
        'image': 'assets/photos/PER-0008-portrait.jpg', 'thumb': 'assets/photos/PER-0008-portrait.jpg',
        'person_ids': ['PER-0008'], 'place_id': 'springsure', 'confidence': 'Confirmed',
        'summary': 'Born 5 February 1878 at Springsure (1878/C/4905), daughter of German wood sorter Christian Strasburg and Mary Anne Jackson. Married Andrew de Courcey in 1901.',
        'highlights': [
            {'label': 'Born Months Before Father’s Death', 'detail': 'Christian Strasburg died 1 August 1878, leaving 22-year-old Mary Anne with infant Mabel.'},
            {'label': 'Bridge of Three Heritages', 'detail': 'Carried Prussian (Uckermark) German, Lancashire convict, and Kilkenny convict ancestry into the de Courcey family.'}
        ],
        'parsed_text': 'Queensland BDM Birth 1878/C/4905 (Springsure); Marriage 8 Mar 1901 to Andrew Edward de Courcey; died Townsville 6 Jul 1950.'
    },
    {
        'id': 'ART-09', 'kind': 'Portrait', 'date': 'c. 1890s', 'title': 'Reuben Alloway & Alice Newnham',
        'subtitle': 'Antique cameo crop · Chatham newlyweds who crossed on the Queen of the South (1865)',
        'image': 'assets/photos/PER-0017-portrait.jpg', 'thumb': 'assets/photos/PER-0017-portrait.jpg',
        'person_ids': ['PER-0017', 'PER-0018'], 'place_id': 'chatham', 'confidence': 'Confirmed',
        'summary': 'Reuben (1845–1927) and Alice (1844–1920) married at St John’s, Chatham on 6 August 1865 and stepped off the Queen of the South in Brisbane four months later, settling at Hughenden.',
        'highlights': [
            {'label': 'Berkshire Constable’s Son', 'detail': 'Reuben’s father Silas Alloway served as a police constable in Berkshire & Brompton, Chatham (mother Jane Rammage).'},
            {'label': 'Sixty-One Years in Queensland', 'detail': 'Moved from Brisbane to Banana (1868) and north-west to Mowbray St, Hughenden; Alice’s 1921 will left ~£296, and Reuben’s 1927 obituary tallied 10 children, 40 grandchildren and 23 great-grandchildren.'}
        ],
        'parsed_text': 'Christened Chatham (1845); married Alice Mary Ann Newnham (6 Aug 1865); assisted passage Queen of the South (8 Dec 1865); died Hughenden 11 Mar 1927 (1927/C/529).'
    },
    {
        'id': 'ART-10', 'kind': 'Name History', 'date': '1830 Engraving', 'title': 'Carrickfergus Castle (Name History Only)',
        'subtitle': 'Newenham 1830 engraving · Stronghold of the Norman surname, NOT proven pedigree',
        'image': 'assets/carrickfergus-1830-newenham.jpg', 'thumb': 'assets/carrickfergus-1830-newenham.jpg',
        'person_ids': ['PER-0047', 'PER-0003'], 'place_id': 'carrickfergus', 'confidence': 'Name History',
        'summary': 'John de Courcy conquered Ulster in 1177 and raised Carrickfergus Castle. Displayed strictly as surname etymology (“of Courcy” in Normandy): no record links our 1790s-Ireland / Limehouse line to Ulster or the Barons Kingsale.',
        'highlights': [
            {'label': 'NAME HISTORY — NOT PROVEN PEDIGREE', 'detail': 'Carrying a Norman surname in Ireland does not prove descent from the medieval earls.'},
            {'label': 'Farthest Known Anchor: 1790s Ireland', 'detail': 'Edward De Courcy Sr (b. c. 1793, Ireland — Possible) with a Ringrone, Co. Cork candidate (1820).'}
        ],
        'parsed_text': 'Historical engraving by Robert O’Callaghan Newenham (1830). Included to illustrate the Norman-Irish origin of the surname “de Courcey” while keeping the open research gap explicit.'
    },
    {
        'id': 'ART-11', 'kind': 'Name History', 'date': 'Heraldry', 'title': 'Traditional de Courcey Arms (Name History)',
        'subtitle': 'Argent, three eagles displayed gules — traditional surname heraldry',
        'image': 'assets/coat-of-arms.png', 'thumb': 'assets/coat-of-arms.png',
        'person_ids': ['PER-0047'], 'place_id': 'courcy', 'confidence': 'Name History',
        'summary': 'Traditional heraldry associated with the Norman-Irish surname de Courcy / Barons Kingsale. Displayed as name heritage only — not a proven genealogical claim.',
        'highlights': [
            {'label': 'Norman Origin: Courcy, Calvados', 'detail': 'Village near Falaise in Normandy, carried into England (1066) and Ireland (1177).'},
            {'label': 'Open Research Frontier', 'detail': 'Finding the exact Irish county and Limehouse baptism (c. 1827) remains the next mystery.'}
        ],
        'parsed_text': 'Blazon: Argent, three eagles displayed gules, ducally crowned or. Associated with the Barons Kingsale; our documented line starts with labourers in Limehouse and a 1790s Ireland candidate.'
    },
    {
        'id': 'ART-12', 'kind': 'Archival Record', 'date': '1822 & 1834', 'title': 'Melzow Burial Entries: Christian & Johanne Strasburg',
        'subtitle': 'BLHA Rep. 5KB 112 · images 66 & 160 · the grandparents’ death entries, read 22 Dec 2026',
        'image': 'assets/artifacts/strasburg-melzow-burials-1822-1834.jpg', 'thumb': 'assets/artifacts/strasburg-melzow-burials-1822-1834-thumb.jpg',
        'person_ids': ['PER-0068', 'PER-0069', 'PER-0066'], 'place_id': 'uckermark', 'confidence': 'Confirmed',
        'summary': 'Two Melzow burial entries (BLHA Rep. 5KB 112, images 66 and 160): Christian Strasburg, herdsman of the colonists, died 13 May 1822 aged 68½; and his widow Johanne Sabine Catharine née Schoen, died 2 May 1834 aged 67 years 6 months. Their reported ages place the grandparents’ births at about 1753–54 and 1766.',
        'highlights': [
            {'label': '1822 — Herdsman of the Colonists', 'detail': 'Died 13 May at 7 p.m. of a stroke, aged 68½; buried 16 May; left a widow and 7 children, 4 still minors.'},
            {'label': '1834 — Widow née Schoen', 'detail': 'Died 2 May 1834 of old age, aged 67y6m; buried 4 May; six adult children; styled widow of the herdsman Christian Strasburg “who died in 1822”.'},
            {'label': 'Two Corrections From These Pages', 'detail': 'The 1822 man was born about 1753–54 — not 1770 or 1778 as an Ancestry extract suggested; and the infant Christian Friedrich buried 3 May 1834 is not the Christian Friedrich born in 1820.'}
        ],
        'parsed_text': 'BLHA Rep. 5KB 112, Melzow burials 1822 (image 66) and 1834 (image 160); read 22 Dec 2026, free DFG-Viewer. Archive claims CLM-0306–CLM-0310; events EVT-0093/0094; source SRC-0195.'
    },
    {
        'id': 'ART-13', 'kind': 'Archival Record', 'date': '1859', 'title': 'Fergitz Death Entry: Dorothea Elisabeth Louise Nitz née Reisener',
        'subtitle': 'BLHA Rep. 5KB 1027 · image 40 · first German record naming a Strasburg daughter at Neuhof',
        'image': 'assets/artifacts/nitz-reisener-death-1859-fergitz.jpg', 'thumb': 'assets/artifacts/nitz-reisener-death-1859-fergitz-thumb.jpg',
        'person_ids': ['PER-0071', 'PER-0012'], 'place_id': 'uckermark', 'confidence': 'Confirmed',
        'summary': 'Death entry of Dorothea Elisabeth Louise Nitz née Reisener, widow, at Fergitz: died Saturday 7 May 1859, buried 10 May, aged 81 years 1 month. Of her four surviving children the fourth is “the wife of thresher Strassburg at Neuhof” — a Probable match to daughter Dorothea, wife of Christian Friedrich Strasburg.',
        'highlights': [
            {'label': 'Died 7 May 1859, Aged 81y 1m', 'detail': 'Buried 10 May 1859 at Fergitz; age places her birth about April 1778.'},
            {'label': 'Fourth Child: Mrs Strassburg of Neuhof', 'detail': 'First German record joining the Nitz and Strasburg families (Probable — neither her first name nor her husband’s is given).'},
            {'label': 'A Conflict With the Compiled Tree', 'detail': 'The entry appears to say her husband Johann Christian Nitz died 45 years earlier (about 1814), against Geneanet’s c. 1880 — dispute DSP-0013.'}
        ],
        'parsed_text': 'BLHA Rep. 5KB 1027, Fergitz deaths 1859 entry 1, image 40; read 22 Dec 2026. Archive claims CLM-0313/0314/0320; event EVT-0096; dispute DSP-0013; source SRC-0195.'
    },
    {
        'id': 'ART-14', 'kind': 'Archival Record', 'date': '1861', 'title': 'Warnitz Baptisms 1861: “Jungfr. Marie Straßburg” as Godmother',
        'subtitle': 'BLHA Rep. 5KB 154 · image 28 · a Strasburg household at Neuhof, May 1861',
        'image': 'assets/artifacts/marie-strassburg-godmother-1861-warnitz.jpg', 'thumb': 'assets/artifacts/marie-strassburg-godmother-1861-warnitz-thumb.jpg',
        'person_ids': ['PER-0011', 'PER-0012', 'PER-0066', 'PER-0067'], 'place_id': 'uckermark', 'confidence': 'Probable',
        'summary': 'Warnitz mit Trumpf und Neuhof births 1861: at a Neuhof child’s baptism on 12 May 1861, godparent 2 is “Jungfr. Marie Straßburg” of Neuhof; a second entry (baptised 20 May) names “Jungfr. Charl. Straßburg”. Marie fits Christian Friedrich’s daughter (born about 1842, later Mary Ash Tiegs) — Probable.',
        'highlights': [
            {'label': '“Jungfr. Marie Straßburg”, Neuhof', 'detail': 'Godparent at the 12 May 1861 baptism of a Neuhof child — probably Christian Friedrich’s daughter Marie, later Mary Ash (Probable).'},
            {'label': '“Jungfr. Charl. Straßburg” (20 May 1861)', 'detail': 'Probably Charlotte Friederike Louise (born Fergitz, July 1840), Christian’s youngest sister (Guess).'},
            {'label': 'Anchors Neuhof in 1861', 'detail': 'Agrees with the Fergitz death entry calling Christian Friedrich “Arbeitsmann zu Neuhof”.'}
        ],
        'parsed_text': 'BLHA Rep. 5KB 154, Warnitz mit Trumpf und Neuhof, births 1861 entries 4 and 5, image 28; read 22 Dec 2026. Archive claims CLM-0315–CLM-0317; source SRC-0195.'
    },
    {
        'id': 'ART-15', 'kind': 'Archival Record', 'date': '22 Dec 2026', 'title': 'Strasburg Lineage Dossier (UPDATE 29)',
        'subtitle': 'Consolidated research dossier · 12 addenda · sources S252–S278',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0011', 'PER-0066', 'PER-0067', 'PER-0068', 'PER-0069'], 'place_id': 'uckermark', 'confidence': 'Probable',
        'doc_lines': [
            'STRASBURG LINEAGE DOSSIER — UPDATE 29',
            'Christian Strasburg of Neuhof, c. 1753–54 – 13 May 1822',
            'Johann Georg Friedrich Strasburg, 9 Nov 1798 – 16 Mar 1855',
            'Christian Friedrich Strasburg, b. 11 Sep 1820 Briest → Queensland 1864',
            'Addenda 1–12: Melzow · Briest · Fergitz · Warnitz registers, free at the BLHA',
            'Hamburg 7 Nov 1863 · Johan Caesar · Moreton Bay 25 Apr 1864'
        ],
        'summary': 'John’s consolidated dossier on the Christian Strasburg line (UPDATE 29, 506 lines): the 1798 Melzow baptism, 1820 Melzow marriage, 1820 Briest baptism, 1822/1834 Melzow burials, 1855/1859/1861 Fergitz deaths, 1861 Warnitz godparent entries, the Hamburg 1863 sailing and the 1864 arrival. Full text linked under Documents → Research Documents.',
        'highlights': [
            {'label': 'From Melzow to Neuhof, 1798–1864', 'detail': 'Four generations fixed by church-book readings, free at the Brandenburg state archive.'},
            {'label': 'Corrected Readings Recorded', 'detail': 'Addenda 5 and 7 correct the 1798 column reading; Addendum 12 calculates the grandparents’ births from their burial ages.'},
            {'label': 'Open Questions Kept', 'detail': 'The 1859 Nitz death year, the 1820 marriage day, the 1855 age, and the missing Queensland marriage record.'}
        ],
        'parsed_text': 'decourceyFamilyResearch/Imported/christian_strasbourg_lineage.md (UPDATE 29, 22 Dec 2026); landing copy documents/christian-strasbourg-lineage.md. Source SRC-0196; decision DEC-0027.'
    },    {
        'id': 'ART-16', 'kind': 'Archival Record', 'date': '23 Dec 2026', 'title': 'Scott & Alloway Family — Database Update (23 Dec 2026)',
        'subtitle': 'Compiled update · sources S1–S25 (Qld BDM, assisted index, Trove) · 14 Alloway children added',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0015', 'PER-0016', 'PER-0017', 'PER-0018', 'PER-0019', 'PER-0020'], 'place_id': 'hughenden', 'confidence': 'Probable',
        'doc_lines': [
            'SCOTT & ALLOWAY FAMILY — DATABASE UPDATE, 23 Dec 2026',
            'Queen of the South, 1865 · Sepia, 1875 · Pension Enquiry 3.11.31',
            'Insolvency 1895 · Goold Island 1908 · Marathon 1906 · Winton ballot 1914',
            'Will of Alice Mary Ann Alloway, 1921 · Obituary of Reuben Henry Alloway, 1927',
            'Fourteen Alloway children (PER-0072–PER-0085) · Silas Alloway & Jane Ramage'
        ],
        'summary': 'John’s consolidated update on the Scott and Alloway lines, compiled 23 Dec 2026 with a confidence grade and source code for every item. Brought into the archive as SRC-0198–SRC-0220, claims CLM-0321–CLM-0395, persons PER-0072–PER-0085, events EVT-0099–EVT-0108, disputes DSP-0014/0015. Full text linked under Documents → Research Documents.',
        'highlights': [
            {'label': 'Arrivals — 1865 and 1875', 'detail': 'Alloways on the Queen of the South (index “Henry, 21” and “Alice, 20”); Scotts on the Sepia, free passages, landing Keppel Bay 18 Jun 1875.'},
            {'label': 'Fourteen Children Recovered', 'detail': 'Four of Silas & Emma, ten of Reuben & Alice — all with Queensland birth registrations.'},
            {'label': 'Conflicts Kept Open', 'detail': 'Henry Scott’s birth year (DSP-0014), which Alloway couple held Goold Island (DSP-0015), and his unproven 1889 death.'}
        ],
        'parsed_text': 'decourceyFamilyResearch/Imported/scott-alloway-database-update-2026-12-23.md; landing copy documents/scott-alloway-database-update-2026-12-23.md; sources SRC-0198–SRC-0220; decision DEC-0028.'
    },
    {
        'id': 'ART-17', 'kind': 'Research Pack', 'date': '23 Dec 2026',
        'title': 'Strasburg Line Handoff Pack — Handoff & All Saved Records (ZIP)',
        'subtitle': 'Handoff document + 43 saved images, pages and scans · 19 MB · download link',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0011', 'PER-0012', 'PER-0066', 'PER-0067', 'PER-0068', 'PER-0069', 'PER-0070', 'PER-0071'], 'place_id': 'uckermark', 'confidence': 'Confirmed',
        'doc_lines': [
            'STRASBURG / NITZ LINE — HANDOFF PACK, 22 DEC 2026',
            'Handoff document: the line, 1864 Johan Caesar, BLHA free-access recipe',
            'BLHA scans: Melzow 5KB 112, Briest 5KB 55, Fergitz 5KB 1027, Warnitz 5KB 154',
            'Geneanet pages · BGJ 2008 Johan Cesar article · QSA search · results note',
            '44 files · ZIP · download below'
        ],
        'summary': 'Downloadable research pack for the Strasburg / Nitz German line: the handoff document (lineage table with confidence labels, the 1864 Johan Caesar and Queensland facts, the BLHA Rep. 5KB free-access recipe, the corrected register readings, open checks and the archive ID map) together with every page saved locally — the BLHA Melzow, Briest and Fergitz/Warnitz scans and crops, the eight Geneanet pages, the BGJ 2008 Johan Cesar pages and PDF, the QSA search page and the results note.',
        'highlights': [
            {'label': 'Handoff Document Included', 'detail': '21 KB markdown: where it stands, Queensland facts, BLHA access recipe and tokens, corrected 1798/1820 readings, open checks (DSP-0013), archive ID map.'},
            {'label': 'All 43 Saved Records', 'detail': 'BLHA Rep. 5KB page spreads and entry crops (Melzow 5KB 112, Briest 5KB 55, Fergitz/Warnitz clippings), Geneanet pages, BGJ 2008, QSA search, results note with SHA-256 table.'},
            {'label': 'Mirror Link', 'detail': 'Also served outside the site at /strasburg/strasburg-handoff-2026-12-22.zip (launchd http.server on :8931 behind Tailscale serve).'}
        ],
        'parsed_text': 'decourceyFamilyResearch/handoffs/2026-12-22-strasburg-handoff.md + decourceyFamilyResearch/media/reference/strasburg-2026-12-22/ zipped 23 Dec 2026; landing copy at assets/artifacts/strasburg-handoff-2026-12-22.zip.',
        'download': 'assets/artifacts/strasburg-handoff-2026-12-22.zip',
        'download_label': 'Download the handoff pack (ZIP, 19 MB)'
    },
    {
        'id': 'ART-18', 'kind': 'Archival Record', 'date': '25 Dec 1823',
        'title': 'St John\'s Kilkenny — Ellen Bowe Baptism Register (NLI D01)',
        'subtitle': 'Thomastown RC baptism register p. 91 · parents Cornˢ Bowe & Mary Lahy · sponsors Michael Lahy & Mary Sullivan · Johnswell',
        'image': 'assets/artifacts/nli-st-johns-p91-ellen-bowe-1823.jpg',
        'thumb': 'assets/artifacts/nli-st-johns-p91-ellen-bowe-1823-thumb.jpg',
        'person_ids': ['PER-0014', 'PER-0043', 'PER-0044', 'PER-0061'], 'place_id': 'thomastown', 'confidence': 'Confirmed',
        'summary': 'NLI Maritime numerique register image of Ellen Bowe\'s 25 December 1823 baptism at St John\'s, Kilkenny. Parents Cornelius Bowe (Johnswell) and Mary Lahy; sponsors Michael Lahy and Mary Sullivan. Read and corrected against the Jim Fleming close-up file — sponsors verified on the image.',
        'highlights': [
            {'label': 'Primary Register Image', 'detail': 'Thomastown RC baptism register p. 91 (book 1823/17 entry 172), read 29 Dec 2026. Jim Fleming corrected spelling: Bowe (not Bow/Bowes); sponsors Michael Lahy & Mary Sullivan.'},
            {'label': 'Sponsor Verification', 'detail': 'Sponsors Michˡ Lahy & Mary Sullivan verified on the close-up image. Sullivan matches the same clerk\'s Own Sullivan four rows above (19 Dec 1823).'},
            {'label': 'Family Link', 'detail': 'Michael Lahy (sponsor, 1823) is Patrick Lahy\'s brother and Mary Lahy\'s sibling — the next generation of the Kilkenny family.'}
        ],
        'parsed_text': 'NLI Maritime numerique, ark:/13030/tf737n989c_0000599; local copy media/reference/mary-lahy-nli-2026-12-29/st_johns_p91_ellen_bowe_1823_12_25.png; source SRC-0241; claims CLM-0121/0123/0124/0399/0400.'
    },
    {
        'id': 'ART-19', 'kind': 'Archival Record', 'date': '25 Dec 1823',
        'title': 'Ellen Bowe Baptism — Close-Up (NLI D01)',
        'subtitle': 'Zoomed register crop · sponsors & parents · Jim Fleming corrected reading',
        'image': 'assets/artifacts/nli-st-johns-p91-ellen-bowe-closeup.jpg',
        'thumb': 'assets/artifacts/nli-st-johns-p91-ellen-bowe-closeup-thumb.jpg',
        'person_ids': ['PER-0014', 'PER-0043', 'PER-0044'], 'place_id': 'thomastown', 'confidence': 'Confirmed',
        'summary': 'Close-up crop of the St John\'s p. 91 register entry for Ellen Bowe, showing the parents, sponsors and Johnswell residence in detail. Verified against the Jim Fleming corrected-by review.',
        'highlights': [
            {'label': 'Corrected Reading', 'detail': 'Jim Fleming corrected the sponsors from \'Mar & Mary Sheils\' to Michael Lahy & Mary Sullivan. The close-up confirms both names.'},
            {'label': 'Residence', 'detail': 'J. Well = Johnswell, the townland where the Lahy/Bowe cluster farmed before emigrating to Co. Carlow.'}
        ],
        'parsed_text': 'Close-up crop of NLI p. 91; local copy media/reference/mary-lahy-nli-2026-12-29/st_johns_p91_ellen_bowe_closeup.png; source SRC-0241.'
    },
    {
        'id': 'ART-20', 'kind': 'Archival Record', 'date': '17 Feb 1788',
        'title': 'St John\'s Kilkenny — Patrick Lahy Baptism Register (NLI D02)',
        'subtitle': 'Thomastown RC marriage/baptism register p. 57 · son of Martin Lahy & Bridget Cain · Bishopslough (Bishopss Lough) · sponsors John Lahy & Marg\'t Shee',
        'image': 'assets/artifacts/nli-thomastown-p57-patrick-lahy-1788.jpg',
        'thumb': 'assets/artifacts/nli-thomastown-p57-patrick-lahy-thumb.jpg',
        'person_ids': ['PER-0061', 'PER-0059', 'PER-0060'], 'place_id': 'thomastown', 'confidence': 'Confirmed',
        'summary': 'NLI Maritime numerique register image of Patrick Lahy\'s 17 February 1788 baptism (born 15 Feb), son of Martin Lahy and Bridget Cain of Bishopslough (Bishopss Lough, ~5 miles S of Thomastown). Sponsors John Lahy (likely brother) and Marg\'t Shee/Shea. Blanked against the close-up image — confirms the register reading over the Kilkenny Observer transcription.',
        'highlights': [
            {'label': 'Primary Register Image', 'detail': 'Thomastown RC register p. 57 (book 1786/10 entry 577), read 29 Dec 2026. Parents named in Latin: Martinus Lahy & Bridget Cain. Residence Bishopss Lough.'},
            {'label': 'Date Resolution', 'detail': 'Register reads 17 Feb 1788. The Kilkenny Observer (15 Nov 1850) also reads 17 Feb. The date-from-birth (15 Feb) is a researcher inference, not on the image. The 17 Feb reading is preferred.'},
            {'label': 'Bishopslough Identified', 'detail': 'Bishopss Lough = modern Bishopston/Bishopistown, Barony of Idsworth — 5 miles S of Thomastown. Historically Carick/early Ballyglin parish.'}
        ],
        'parsed_text': 'NLI Maritime numerique, ark:/13030/tf737n989c_0000554; local copy media/reference/mary-lahy-nli-2026-12-29/thomastown_p57_patrick_lahy_1788_02_17.png; source SRC-0242; claims CLM-0140/0141/0142/0401/0404.'
    },
    {
        'id': 'ART-21', 'kind': 'Archival Record', 'date': '17 Feb 1788',
        'title': 'Patrick Lahy Baptism — Close-Up (NLI D02)',
        'subtitle': 'Zoomed register crop · parents Martin Lahy & Bridget Cain · Bishopslough · sponsors',
        'image': 'assets/artifacts/nli-thomastown-p57-patrick-lahy-closeup.jpg',
        'thumb': 'assets/artifacts/nli-thomastown-p57-patrick-lahy-closeup-thumb.jpg',
        'person_ids': ['PER-0061', 'PER-0059', 'PER-0060'], 'place_id': 'thomastown', 'confidence': 'Confirmed',
        'summary': 'Close-up crop of the Thomastown p. 57 register entry for Patrick Lahy, showing parents, sponsors and Bishopslough residence in detail. Blanked against the NLI image 29 Dec 2026.',
        'highlights': [
            {'label': 'Parents Named', 'detail': 'Martinus Lahy & Bridget Cain — the primary register names both parents directly. Martin Lahy (alias Michael — same person per Jim Fleming) and Bridget Cain/Kain of Bishopslough.'},
            {'label': 'Residence', 'detail': 'Bishopss Lough (Bishopslough) — the family farmed here by 1787 before moving into Johnswell parish (St John\'s).'}
        ],
        'parsed_text': 'Close-up crop of NLI p. 57; local copy media/reference/mary-lahy-nli-2026-12-29/thomastown_p57_patrick_lahy_closeup.png; source SRC-0242.'
    },
    {
        'id': 'ART-22', 'kind': 'Archival Record', 'date': 'Feb/Mar 1787',
        'title': 'Thomastown Marriage Register p. 374 — Nicholas Power & Mary Lahy (NLI D03)',
        'subtitle': 'Collateral Lahy/Leahy sightings · witnesses John Power & Rich.d Lahy · residence Legan',
        'image': 'assets/artifacts/nli-thomastown-p374-power-lahy-1787.jpg',
        'thumb': 'assets/artifacts/nli-thomastown-p374-power-lahy-1787-thumb.jpg',
        'person_ids': ['PER-0059', 'PER-0060'], 'place_id': 'thomastown', 'confidence': 'Probable',
        'summary': 'NLI register image of the Thomastown marriage register p. 374 (Feb/Mar 1787): Nicholas Power married Mary Lahy, witnessed by John Power and Richard Lahy, residence Legan. This is part of the audit of pp. 370–375 (1786–1789) — no Martin Lahy / Bridget Cain marriage found, but the local Lahy/Leahy cluster strengthens the Kilkenny parish context.',
        'highlights': [
            {'label': 'Negative Search', 'detail': 'Audited pp. 370–375 with no marriage record for Martin Lahy or Bridget Cain found. Earliest visible entry is 10 Nov 1787. The 1766 Religious Census page 2 is still unavailable.'},
            {'label': 'Collateral Sightings', 'detail': 'p. 56 (28 Dec 1787): Bridget Leahy sponsor. p. 57 (27 Jan 1788): Michael Lahy sponsor, Thomastown P., Legan. p. 374: Nicholas Power & Mary Lahy, witnesses John Power & Rich.d Lahy, Legan.'},
            {'label': 'Marriage Window', 'detail': 'Estimated ~1782–1787 (before first child Mary, baptised 1787). The surviving registers begin 10 Nov 1787.'}
        ],
        'parsed_text': 'NLI Maritime numerique, ark:/13030/tf737n989c_0000554; local copy media/reference/mary-lahy-nli-2026-12-29/thomastown_p374_nicholas_power_mary_lahy_1787.png; source SRC-0243; claims CLM-0131/0135/0147.'
    },
    {
        'id': 'ART-23', 'kind': 'Archival Record', 'date': '29 Dec 2026',
        'title': 'Mary Lahy NLI Parish Register Handoff (29 Dec 2026)',
        'subtitle': 'Compiled research file · St John\'s p. 91 · Thomastown pp. 56–57 · audit of pp. 370–375 · Bishopslough identification · Jim Fleming correction',
        'image': None, 'thumb': None,
        'person_ids': ['PER-0043', 'PER-0044', 'PER-0059', 'PER-0060', 'PER-0061', 'PER-0014'], 'place_id': 'thomastown', 'confidence': 'Confirmed',
        'doc_lines': [
            'MARY LAHY NLI PARISH REGISTER HANDOFF — 29 DEC 2026',
            'D01: St John\'s p. 91 — Ellen Bowe baptism, 25 Dec 1823 (Cornˢ Bowe & Mary Lahy, sponsors Michˡ Lahy & Mary Sullivan)',
            'D02: Thomastown p. 57 — Patrick Lahy baptism, 17 Feb 1788 (Martin Lahy & Bridget Cain, Bishopslough)',
            'D03: Thomastown pp. 370–375 — audit, no Martin/Bridget marriage; collateral Lahy/Leahy sightings',
            'Bishopslough (Bishopss Lough) identified as the family townland',
            'Jim Fleming corrected reading: sponsors Michael Lahy & Mary Sullivan (not Sheils)'
        ],
        'summary': 'Compiled handoff document synthesising the NLI register reads, the Kilkenny Observer (1850), the Jim Fleming corrected file, and the audit of the surviving Thomastown marriage registers. Includes the Bishopslough identification, the negative search result for the Martin Lahy / Bridget Cain marriage, and the collateral Lahy/Leahy sightings in the same parish cluster.',
        'highlights': [
            {'label': 'Three Register Reads', 'detail': 'D01 (St John\'s p. 91, Ellen Bowe 1823), D02 (Thomastown p. 57, Patrick Lahy 1788), D03 (Thomastown pp. 370–375, audit of 1786–1789 marriages).'},
            {'label': 'Negative Search', 'detail': 'No Martin Lahy / Bridget Cain marriage found in the surviving registers. Estimated window ~1782–1787. The 1766 Religious Census page 2 is still unavailable.'},
            {'label': 'Bishopslough Identified', 'detail': 'Bishopss Lough = modern Bishopston/Bishopistown, Barony of Idsworth. The family farmed here by 1787 before moving into Johnswell parish.'}
        ],
        'parsed_text': 'decourceyFamilyResearch/handoffs/mary_lahy_nli_handoff.md; landing copy documents/mary-lahy-nli-handoff-2026-12-29.md; source SRC-0244; claims CLM-0399–CLM-0404.'
    },
]

def get_media(pid):
    photo_dir = LANDING / 'assets' / 'photos'
    avatar_dir = photo_dir / 'avatars'
    photo = None
    for fn in [f'{pid}-medallion.jpg', f'{pid}-portrait.jpg', f'{pid}.jpg']:
        if (photo_dir / fn).exists():
            photo = f'assets/photos/{fn}'
            break
    avatar = f'assets/photos/avatars/{pid}.jpg' if (avatar_dir / f'{pid}.jpg').exists() else photo
    return photo, avatar

def extract_year(s):
    if not s: return None
    m = re.search(r'(1[6-9]\d{2}|20\d{2})', str(s))
    return int(m.group(1)) if m else None

def short_name(name, pid=None):
    overrides = {
        'PER-0001': 'Edward de Courcey',
        'PER-0002': 'Ellen Cassidy',
        'PER-0003': 'Edward D. de Courcey',
        'PER-0004': 'Ellen Ragan',
        'PER-0005': 'Andrew de Courcey',
        'PER-0008': 'Mabel Strasburg',
        'PER-0009': 'Christian Strasburg',
        'PER-0010': 'Mary Anne Jackson',
        'PER-0015': 'Silas Alloway',
        'PER-0016': 'Emma Jane Scott',
        'PER-0017': 'Reuben Alloway',
        'PER-0018': 'Alice Newnham',
        'PER-0019': 'Henry Scott',
        'PER-0020': 'Fanny Beadle',
        'PER-0021': 'Alfred R. Newnham',
        'PER-0047': 'Edward De Courcy Sr',
        'PER-0050': 'Margaret Connell',
    }
    if pid in overrides:
        return overrides[pid]
    s = re.sub(r'\s*\([^)]*\)', '', name).strip()
    s = s.replace('Frederick William', 'F. W.')
    s = s.replace(', later Alloway', '').strip()
    return s

# Build persons dictionary (direct bloodline ancestors + George & Annie's descendants for fan drawer clicks)
persons_out = {}
children_map = {pid: [] for pid in DIRECT_BLOODLINE_IDS}
for child, (f, m) in PARENTS.items():
    if child not in DIRECT_BLOODLINE_IDS: continue
    if f in children_map: children_map[f].append(child)
    if m in children_map: children_map[m].append(child)

children_map['PER-0006'].extend([d['id'] for d in DESCENDANTS])
children_map['PER-0007'].extend([d['id'] for d in DESCENDANTS])

spouse_map = {pid: [] for pid in DIRECT_BLOODLINE_IDS}
for a, b, dt, pl in SPOUSES:
    if a in spouse_map and b in spouse_map:
        spouse_map[a].append({'id': b, 'date': dt, 'place': pl})
        spouse_map[b].append({'id': a, 'date': dt, 'place': pl})

claims_by_pid = {}
for c in claims_raw:
    subj = c.get('subject')
    if subj in DIRECT_BLOODLINE_IDS:
        claims_by_pid.setdefault(subj, []).append(c)

for pid in sorted(DIRECT_BLOODLINE_IDS):
    p = persons_raw[pid]
    photo, avatar = get_media(pid)
    b = p.get('approximate_birth_date') or ''
    d = p.get('approximate_death_date') or ''
    by, dy = extract_year(b), extract_year(d)
    if by and dy: lifespan = f'{by} – {dy}'
    elif by: lifespan = f'b. {b}'
    elif dy: lifespan = f'd. {dy}'
    else: lifespan = 'Dates unrecorded'

    p_claims = claims_by_pid.get(pid, [])
    src_ids = []
    compact_claims = []
    for c in p_claims:
        evs = c.get('source_evidence') or []
        for ev in evs:
            sid = ev.get('source_id')
            if sid and sid not in src_ids:
                src_ids.append(sid)
        compact_claims.append({
            'id': c['id'],
            'predicate': c.get('predicate','').replace('_', ' '),
            'value': c.get('value') or (persons_raw.get(c.get('object'),{}).get('primary_name') if c.get('object') else ''),
            'confidence': c.get('confidence', 'Possible'),
            'status': c.get('assessment_status', ''),
            'note': (c.get('research_note') or '')[:260],
            'sources': [ev.get('source_id') for ev in evs if ev.get('source_id')]
        })

    p_events = []
    for ev in CURATED_EVENTS:
        yr, dstr, etype, title, desc, plid, pids, conf, sids, sflag = ev
        if pid in pids:
            p_events.append({
                'year': yr, 'date': dstr, 'type': etype, 'title': title,
                'desc': desc, 'place_id': plid, 'place_name': PLACES[plid]['name'],
                'confidence': conf
            })

    p_arts = [a['id'] for a in ARTIFACTS if pid in a['person_ids']]
    f_id, m_id = PARENTS.get(pid, (None, None))

    persons_out[pid] = {
        'id': pid,
        'name': p['primary_name'],
        'short_name': short_name(p['primary_name'], pid),
        'variants': p.get('name_variants') or [],
        'birth': b, 'death': d, 'birth_year': by, 'death_year': dy,
        'lifespan': lifespan,
        'line': LINE_OF.get(pid, 'union'),
        'relation': REL_LABEL.get(pid, 'Direct Ancestor'),
        'is_descendant': False,
        'photo': photo, 'avatar': avatar,
        'summary': (p.get('summary') or '').strip(),
        'notes': (p.get('research_notes') or p.get('notes') or '').strip(),
        'father_id': f_id, 'mother_id': m_id,
        'spouses': spouse_map.get(pid, []),
        'children': children_map.get(pid, []),
        'events': sorted(p_events, key=lambda x: x['year']),
        'claims': compact_claims,
        'source_ids': src_ids,
        'artifact_ids': p_arts,
    }

# Register descendant entries so clicking bottom-half descendant wedges opens a clean Person Drawer
def register_descendants(nodes, gen_lbl, parent_id, step=False, via_step=False):
    for n in nodes:
        nid = n['id']
        raw_p = persons_raw.get(nid, {})
        is_step = step or bool(n.get('step'))
        if is_step:
            # Step-line people are labelled by relationship only; the chart draws
            # non-blood links dashed instead of adding "not a blood relation" notes.
            rel = gen_lbl if gen_lbl.lower().startswith('step') else 'Step-' + gen_lbl[0].lower() + gen_lbl[1:]
            summary = f"{rel}." + (f" Spouse/Partner: {n['spouse']}." if n.get('spouse') else '')
        else:
            rel = gen_lbl
            summary = (raw_p.get('summary') or f"{gen_lbl} of George Phillip de Courcey & Annie Alloway." + (f" Spouse/Partner: {n['spouse']}." if n.get('spouse') else ''))
        persons_out[nid] = {
            'id': nid,
            'name': n['name'],
            'short_name': n['short'],
            'variants': raw_p.get('name_variants') or [],
            'birth': raw_p.get('approximate_birth_date') or '',
            'death': raw_p.get('approximate_death_date') or '',
            'birth_year': extract_year(n.get('lifespan', '')),
            'death_year': None,
            'lifespan': n.get('lifespan', ''),
            'line': 'descendant',
            'relation': rel,
            'is_descendant': not is_step,
            'step': is_step,
            'step_parent_id': parent_id if via_step else None,
            'photo': n.get('avatar'),
            'avatar': n.get('avatar'),
            'summary': summary,
            'notes': (raw_p.get('research_notes') or raw_p.get('notes') or 'Recorded on the handwritten de Courcey family chart (SRC-0025).'),
            'father_id': None if via_step else ('PER-0006' if parent_id == 'CENTER' else parent_id),
            'mother_id': None if via_step else ('PER-0007' if parent_id == 'CENTER' else None),
            'spouses': [],
            'children': [c['id'] for c in n.get('children', [])],
            'events': [],
            'claims': [],
            'source_ids': ['SRC-0025'] if 'SRC-0025' in sources_raw else [],
            'artifact_ids': [],
        }
        next_lbl = 'Grandchild of George & Annie' if 'Child' in gen_lbl else 'Great-grandchild of George & Annie'
        register_descendants(n.get('children', []), next_lbl, nid, step=is_step)
        register_descendants(n.get('stepchildren', []), 'Stepchild', nid, step=True, via_step=True)

register_descendants(DESCENDANTS, 'Child of George & Annie', 'CENTER')

# Build places output (strictly direct bloodline only)
places_out = {}
for plid, pl in PLACES.items():
    evs, pids, years = [], [], []
    for idx, ev in enumerate(CURATED_EVENTS):
        yr, dstr, etype, title, desc, epl, epids, conf, sids, sflag = ev
        if epl == plid:
            clean_epids = [ep for ep in epids if ep in DIRECT_BLOODLINE_IDS]
            evs.append({
                'id': f'EV-{idx:02d}', 'year': yr, 'date': dstr, 'type': etype,
                'title': title, 'desc': desc, 'person_ids': clean_epids, 'confidence': conf
            })
            years.append(yr)
            for ep in clean_epids:
                if ep not in pids: pids.append(ep)
    arts = [a['id'] for a in ARTIFACTS if a['place_id'] == plid]
    span = f'{min(years)} – {max(years)}' if years else ('Name History' if pl['tag'] == 'name-history' else '')
    places_out[plid] = {
        'id': plid, 'name': pl['name'], 'region': pl['region'],
        'lat': pl['lat'], 'lng': pl['lng'], 'tag': pl['tag'], 'blurb': pl['blurb'],
        'span': span, 'event_count': len(evs), 'person_ids': pids,
        'events': sorted(evs, key=lambda x: x['year']), 'artifact_ids': arts,
    }

# Compact referenced sources
ref_sids = set()
for p in persons_out.values():
    ref_sids.update(p['source_ids'])
sources_out = {}
for sid in sorted(ref_sids):
    s = sources_raw.get(sid)
    if not s: continue
    sources_out[sid] = {
        'id': sid, 'title': s.get('title') or sid, 'type': s.get('source_type') or '',
        'repo': s.get('repository') or '', 'reg': s.get('registration_id') or '',
        'date': s.get('record_date') or '',
        'excerpt': (s.get('exact_excerpt') or s.get('abstract') or s.get('transcription') or '')[:320],
        'url': s.get('original_url') or ''
    }

# Timeline (strictly direct bloodline only; never attach Name History thumbnails to documented events)
timeline_out = []
for idx, ev in enumerate(sorted(CURATED_EVENTS, key=lambda x: x[0])):
    yr, dstr, etype, title, desc, plid, pids, conf, sids, sflag = ev
    clean_pids = [p for p in pids if p in DIRECT_BLOODLINE_IDS]
    thumb = None
    for a in ARTIFACTS:
        if a['kind'] == 'Name History': continue
        if a['thumb'] and (a['place_id'] == plid or any(pid in a['person_ids'] for pid in clean_pids)):
            thumb = a['thumb']
            break
    timeline_out.append({
        'id': f'TL-{idx:02d}', 'year': yr, 'date': dstr, 'type': etype,
        'title': title, 'desc': desc, 'place_id': plid, 'place_name': PLACES[plid]['name'],
        'person_ids': clean_pids, 'confidence': conf, 'story': sflag, 'thumb': thumb
    })

payload = {
    'meta': {
        'title': 'The de Courcey & Alloway Family',
        'subtitle': 'Direct Bloodline Archive · Four Lines to Queensland (1753–2000)',
        'center_person_id': 'PER-0006',
        'center_spouse_id': 'PER-0007',
        'direct_bloodline_count': len(DIRECT_BLOODLINE_IDS),
        'place_count': len(places_out),
        'source_count': len(sources_out),
        'event_count': len(timeline_out),
    },
    'ancestor_slots': ANCESTOR_SLOTS,
    'descendants': DESCENDANTS,
    'persons': persons_out,
    'places': places_out,
    'voyages': VOYAGES,
    'artifacts': ARTIFACTS,
    'timeline': timeline_out,
    'sources': sources_out,
}

# Strict automated verification before writing
forbidden_on_map = {'PER-0035', 'PER-0036', 'PER-0037', 'PER-0038', 'PER-0039', 'PER-0040', 'PER-0041', 'PER-0026', 'PER-0027'}
for plid, pl in places_out.items():
    assert plid not in {'kanchanaburi', 'tully', 'vancouver'}, f"Forbidden place {plid}"
    assert not (set(pl['person_ids']) & forbidden_on_map), f"Forbidden person on place {plid}: {pl['person_ids']}"
for ev in timeline_out:
    assert not (set(ev['person_ids']) & forbidden_on_map), f"Forbidden person on timeline: {ev}"

# Build-time privacy lock for all living relatives below the main couple
from privacy_lock import apply_privacy_lock
_priv = apply_privacy_lock(payload, site_name='de Courcey')
print(f"  Privacy lock: {_priv['living_total']} living ({_priv['locked']} locked, {_priv['name_only']} name_only, {_priv['public']} public) — 0 leaks")

json_text = json.dumps(payload, indent=2, ensure_ascii=False)
OUT.write_text(json_text)
OUT_JS = LANDING / 'explorer-data.js'
OUT_JS.write_text('window.EXPLORER_DATA = ' + json.dumps(payload, separators=(',', ':'), ensure_ascii=False) + ';\n')
print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes) + {OUT_JS} ({OUT_JS.stat().st_size:,} bytes) — ALL STRICT BLOODLINE ASSERTIONS PASSED")
print(f"  Direct Bloodline: {len(DIRECT_BLOODLINE_IDS)} | Ancestor Slots: {len(ANCESTOR_SLOTS)} | Descendant Branches: {len(DESCENDANTS)} | Places: {len(places_out)} | Events: {len(timeline_out)} | Artifacts: {len(ARTIFACTS)} | Sources: {len(sources_out)}")

# Refresh the advanced-tree export (genealib-tree.html) from the data just written.
import subprocess, sys
try:
    subprocess.run([sys.executable, str(LANDING / 'tools' / 'build_genealib.py')], check=True)
except Exception as exc:
    print(f"NOTE: advanced-tree export (genealib-tree.html) not rebuilt: {exc}")
