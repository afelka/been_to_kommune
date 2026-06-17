"""Render a map of Danish kommunes Erdem & Muge have been to."""
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path
from shapely.affinity import translate as _shp_translate
from matplotlib.offsetbox import TextArea, HPacker, AnchoredOffsetbox

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR
OUT_DIR = BASE_DIR / "images"

# 1. Load the list of places visited
been_df = pd.read_excel(DATA_DIR / 'been.xlsx')
been_list = been_df['been'].tolist()

# 2. Load polygons
gdf = gpd.read_file(DATA_DIR / 'data-admin-dk-localadmin-polygon.shp')


def normalize(s: str) -> str:
    '''Normalize a string for matching: lowercase, replace Danish chars, strip.'''
    if not isinstance(s, str):
        return ''
    s = s.lower()
    s = (s.replace('ø', 'o').replace('æ', 'a').replace('å', 'a')
          .replace('oe', 'o').replace('ae', 'a').replace('aa', 'a'))
    return s.strip()


# Town/place -> kommune mapping for non-direct matches with kommune names. This is done manually.
TOWN_TO_KOMMUNE = {
    'Asnaes': 'Odsherred',
    'Borre': 'Vordingborg',
    'Byrum': 'Laeso',
    'Ebeltoft': 'Syddjurs',
    'Egaa': 'Aarhus',
    'Faaborg': 'Faaborg-Midtfyn',
    'Ferring': 'Lemvig',
    'Gjern': 'Silkeborg',
    'Gram': 'Haderslev',
    'Grenaa': 'Norddjurs',
    'Hadsten': 'Favrskov',
    'Hanstholm': 'Thisted',
    'Hjemsted': 'Tonder',
    'Hobro': 'Mariagerfjord',
    'Hornslet': 'Syddjurs',
    'Hvide Sande': 'Ringkobing-Skjern',
    'Jelling': 'Vejle',
    'Jystrup': 'Ringsted',
    'Klitmoeller': 'Thisted',
    'Kvaerndrup': 'Faaborg-Midtfyn',
    'Lild Strand': 'Thisted',
    'Lintrup': 'Vejen',
    'Mariager': 'Mariagerfjord',
    'Maribo': 'Lolland',
    'Marielyst': 'Guldborgsund',
    'Martofte': 'Kerteminde',
    'Munkebo': 'Kerteminde',
    'Nakskov': 'Lolland',
    'Noerresundby': 'Aalborg',
    'Nykobing Mors': 'Morso',
    'Ribe': 'Esbjerg',
    'Ringkobing': 'Ringkobing-Skjern',
    'Rubjerg': 'Hjorring',
    'Rudkoebing': 'Langeland',
    'Ruds Vedby': 'Soro',
    'Ry': 'Skanderborg',
    'Saksild': 'Odder',
    'Sjaellands Odde': 'Odsherred',
    'Skagen': 'Frederikshavn',
    'Skoedstrup': 'Aarhus',
    'Sonderod': 'Holbaek',
    'Sondervig': 'Ringkobing-Skjern',
    'Spoettrup': 'Skive',
    'Stege': 'Vordingborg',
    'Stenlille': 'Soro',
    'Tasinge': 'Svendborg',
    'Taulov': 'Fredericia',
    'Thorsminde': 'Holstebro',
    'Thyboron': 'Lemvig',
    'Toreby': 'Guldborgsund',
    'Tranekaer': 'Langeland',
    'Tuno By': 'Odder',
    'Vorupor': 'Thisted',
    'Humlebaek': 'Fredensborg',
    'Kastrup': 'Tarnby',
    'Amager': 'Copenhagen',
    'Farsoe': 'Vesthimmerland',
    'Uldum': 'Hedensted',
    'Vissenbjerg': 'Assens',
}

# Kommunes that are on Zealand (Region Sjælland + Region
# Hovedstaden, minus Bornholm). Labels for not-visited members of this set
# are hidden to reduce clutter around Copenhagen.
ZEALAND_KOMMUNES = {
    # Greater Copenhagen
    'Copenhagen', 'Frederiksberg', 'Albertslund', 'Ballerup', 'Brondby',
    'Dragor', 'Gentofte', 'Gladsaxe', 'Glostrup', 'Herlev', 'Hvidovre',
    'Hoje-Taastrup', 'Ishoj', 'Lyngby-Taarbaek', 'Rodovre', 'Tarnby',
    'Vallensbaek',
    # North Zealand
    'Allerod', 'Egedal', 'Fredensborg', 'Frederikssund', 'Fureso',
    'Gribskov', 'Halsnaes', 'Helsingor', 'Hillerod', 'Horsholm',
    'Rudersdal'
}

# Build set of visited kommunes
kommune_norm_to_real = {normalize(n): n for n in gdf['name']}
visited_kommunes = set()
unmatched = []
mapping_log = []
for place in been_list:
    if place in TOWN_TO_KOMMUNE:
        k = TOWN_TO_KOMMUNE[place]
        if k in gdf['name'].values:
            visited_kommunes.add(k)
            mapping_log.append((place, k))
        else:
            unmatched.append((place, f'kommune "{k}" not in shapefile'))
    else:
        n = normalize(place)
        if n in kommune_norm_to_real:
            k = kommune_norm_to_real[n]
            visited_kommunes.add(k)
            mapping_log.append((place, k))
        else:
            unmatched.append((place, 'no match found'))

print(f"Visited kommunes: {len(visited_kommunes)}")
print(f"Unmatched entries: {len(unmatched)}")
for u in unmatched:
    print(f"  - {u}")

# Build the map
gdf['visited'] = gdf['name'].isin(visited_kommunes)
gdf_proj = gdf.to_crs(epsg=25832)

# --- Bornholm inset: move Bornholm + Christianso into the empty Kattegat
# area above Zealand so the mainland map can be drawn larger.
BORNHOLM_NAMES = {'Bornholm', 'Christianso'}
# Offset from Bornholm's current centre to the inset target (meters)
BORNHOLM_DX = -180000
BORNHOLM_DY =  170000

def _shift_geom(g):
    return _shp_translate(g, xoff=BORNHOLM_DX, yoff=BORNHOLM_DY)

mask = gdf_proj['name'].isin(BORNHOLM_NAMES)
gdf_proj.loc[mask, 'geometry'] = gdf_proj.loc[mask, 'geometry'].apply(_shift_geom)

# Compute the inset bounding box (with a small margin) for the frame
_bh = gdf_proj[mask]
_minx, _miny, _maxx, _maxy = _bh.total_bounds
_pad = 6000
INSET_BOX = (_minx - _pad, _miny - _pad, _maxx + _pad, _maxy + _pad)

# Christiansø is administered directly by the Ministry of Defence, not a kommune
TOTAL_KOMMUNES = int((gdf['name'] != 'Christianso').sum())
VISITED_COUNT = len(visited_kommunes)
pct = 100 * VISITED_COUNT / TOTAL_KOMMUNES

fig, ax = plt.subplots(figsize=(15, 16), facecolor='white')

not_v = gdf_proj[~gdf_proj['visited']]
not_v.plot(ax=ax, facecolor='white', edgecolor='#888888', linewidth=0.6)

visited = gdf_proj[gdf_proj['visited']]
visited.plot(ax=ax, facecolor='#d7263d', edgecolor='#7a1320',
             linewidth=0.7, alpha=0.9)

# White blanker beneath the inset so any underlying geometry (like
# Anholt, which belongs to Norddjurs) doesn't show through.
_bx, _by, _bX, _bY = INSET_BOX
ax.add_patch(mpatches.Rectangle(
    (_bx, _by), _bX - _bx, _bY - _by,
    facecolor='white', edgecolor='none', zorder=1.5))
# Then re-draw Bornholm + Christianso on top
gdf_proj[gdf_proj['name'].isin(BORNHOLM_NAMES) & ~gdf_proj['visited']].plot(
    ax=ax, facecolor='white', edgecolor='#888888', linewidth=0.6, zorder=1.8)
gdf_proj[gdf_proj['name'].isin(BORNHOLM_NAMES) & gdf_proj['visited']].plot(
    ax=ax, facecolor='#d7263d', edgecolor='#7a1320', linewidth=0.7,
    alpha=0.9, zorder=1.8)
# Thin frame around the Bornholm inset
ax.add_patch(mpatches.Rectangle(
    (_bx, _by), _bX - _bx, _bY - _by,
    fill=False, edgecolor='#888888', linewidth=0.8,
    linestyle='--', zorder=2))
# Small caption above the inset
ax.text((_bx + _bX) / 2, _bY + 4000, 'Bornholm',
        ha='center', va='bottom', fontsize=9, color='#555555',
        fontstyle='italic')

# Manual label offsets (in meters, EPSG:25832) for small/overlapping
# kommunes. The label is drawn at centroid + offset, with a thin leader
# line back to the centroid.
LABEL_OFFSETS = {
    'Frederiksberg': (-22000,  8000),
    'Copenhagen':    (  8000,  4000),
    'Tarnby':        (  9000, -5000),
    'Dragor':        ( 14000, -6000),
}

# Label every visited kommune. For not-visited, only label selected ones
# to reduce clutter around Copenhagen.
for _, row in gdf_proj.iterrows():
    if row['name'] == 'Christianso':
        continue
    c = row.geometry.representative_point()
    cx, cy = c.x, c.y
    name = row['name']
    if row['visited']:
        if name in LABEL_OFFSETS:
            dx, dy = LABEL_OFFSETS[name]
            lx, ly = cx + dx, cy + dy
            ax.plot([cx, lx], [cy, ly], color='#7a1320',
                    linewidth=0.6, zorder=3)
            ax.annotate(name, xy=(lx, ly),
                        ha='center', va='center', fontsize=7.5,
                        color='black', fontweight='bold',
                        bbox=dict(facecolor='white', alpha=0.9,
                                  edgecolor='#7a1320', linewidth=0.4,
                                  boxstyle='round,pad=0.2'), zorder=4)
        else:
            ax.annotate(name, xy=(cx, cy),
                        ha='center', va='center', fontsize=7.5,
                        color='black', fontweight='bold',
                        bbox=dict(facecolor='white', alpha=0.78,
                                  edgecolor='none',
                                  boxstyle='round,pad=0.18'))
    elif name not in ZEALAND_KOMMUNES:
        ax.annotate(name, xy=(cx, cy),
                    ha='center', va='center', fontsize=6.5,
                    color='#555555', fontstyle='italic')

ax.set_axis_off()

fig.text(0.06, 0.955, "Danish kommunes we have been to",
         ha='left', va='top', fontsize=22, fontweight='bold')
fig.text(0.06, 0.918, f"{VISITED_COUNT} / {TOTAL_KOMMUNES} kommunes  -  {pct:.0f}%",
         ha='left', va='top', fontsize=15, color='#d7263d',
         fontweight='bold')

red_patch = mpatches.Patch(facecolor='#d7263d', edgecolor='#7a1320',
                           label='Visited')
white_patch = mpatches.Patch(facecolor='white', edgecolor='#888888',
                             label='Not visited')
fig.legend(handles=[red_patch, white_patch],
           loc='upper left', bbox_to_anchor=(0.06, 0.895),
           frameon=False, fontsize=12)

# Methodology footnote
# Footnote: mix a red "Visited" cue with the rest of the sentence in gray
_foot_props = dict(fontsize=10, fontstyle='italic')
_ta_red = TextArea('"Visited"',
                   textprops=dict(color='#d7263d', fontweight='bold',
                                  **_foot_props))
_ta_rest = TextArea(
    ' means we stopped in the kommune \u2014 for a museum or attraction, '
    'a meal at a restaurant, or an overnight stay. Passing through by car '
    'or train doesn\u2019t count.',
    textprops=dict(color='#666666', **_foot_props))
_hp = HPacker(children=[_ta_red, _ta_rest], pad=0, sep=0, align='baseline')
fig.add_artist(AnchoredOffsetbox(
    loc='lower left', child=_hp, frameon=False,
    bbox_to_anchor=(0.06, 0.015), bbox_transform=fig.transFigure,
    pad=0, borderpad=0))

plt.tight_layout()
out_path = OUT_DIR / 'denmark_kommunes_visited.png'
plt.savefig(out_path, dpi=220, bbox_inches='tight', facecolor='white')
print(f"Saved: {out_path}")
