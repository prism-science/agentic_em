# EXPT_2 Fig. (port of EXPT_1 figs/particles/orientations.py; arm3 = arm3_rep3, maps J743 / J726)
# Fig. view distribution (Section 3). Data: work/s34/views_<key>.npz + out/s34_frame.json + out/s34_orient.json
# (scripts/s34_orient.py): view direction of every particle behind each arm's final consensus map (arm 1 J513,
# arm 2 J511, arm 3 J743; 0.78-1.73 M particles) in the membrane frame of 7S8L.
# A  Mollweide (equal-area) map of view directions: latitude = angle above the membrane plane (top = looking from the
#    extracellular side, bottom = from the G protein side), longitude = azimuth about the membrane normal. Particles per
#    equal-area bin (2.5 deg; Gaussian smoothing, sigma 1 bin, wrapped in longitude) relative to a uniform distribution, log
#    scale 0.1-10x; colour runs light grey -> arm colour -> dark arm shade (> 1x = more than uniform). Graticule every 30 deg.
# B  View-angle profile: particles per unit solid angle vs latitude (all longitudes), relative to uniform (= 1, dotted).
#    Shaded band = side views (|latitude| < 30 deg). Numbers: fraction of side views (< 30 deg) and top/bottom views
#    (>= 60 deg), and the sampling compensation factor (SCF; 1 = uniform), from out/s34_orient.json.
#    Pictures: the complex (7S8L, 8 A surface) seen from the G protein side, the side and the extracellular side
#    (figs/particles/views_render.py), in the order of B's x-axis; below each, the matched 2D projection of the published
#    map (half-map mean, unmasked: micelle included; figs/particles/views_project.py), i.e. how that view looks in a
#    micrograph / 2D class average.
# Plain python: harness/local/envs/cctbx/bin/python eval_rep1/figs/particles/orientations.py
import json
from matplotlib.colors import LinearSegmentedColormap, LogNorm, to_rgb
from scipy import ndimage
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'
exec(open(f'{E}/figs/lib/sfi.py').read())
n = np.array(json.load(open(f'{E}/out/s34_frame.json'))['normal_model_frame'])
ex = np.array([1.0, 0, 0]) - n[0] * n; ex /= np.linalg.norm(ex); ey = np.cross(n, ex)
OR = json.load(open(f'{E}/out/s34_orient.json'))
KEYS = [('arm1_J513', 'arm1'), ('arm2_J511', 'arm2'), ('arm3_J743', 'arm3')]
NLON, NLAT = 144, 72
lon_e = np.linspace(-np.pi, np.pi, NLON + 1); lat_e = np.arcsin(np.linspace(-1, 1, NLAT + 1))     # equal-area bins
Hh, PROF = {}, {}
for key, arm in KEYS:
    d = np.load(f'{E}/work/s34/views_{key}.npz')['d'].astype(np.float64)
    lat = np.arcsin(np.clip(d @ n, -1, 1)); lon = np.arctan2(d @ ey, d @ ex)
    h, _, _ = np.histogram2d(lon, lat, [lon_e, lat_e]); h = h / h.mean()
    Hh[arm] = ndimage.gaussian_filter(h, 1.0, mode=('wrap', 'nearest'))
    p, e = np.histogram(np.sin(lat), np.linspace(-1, 1, 61)); PROF[arm] = (np.degrees(np.arcsin((e[:-1] + e[1:]) / 2)), p / p.mean())

def shade(c, f): r = np.array(to_rgb(c)); return tuple(r * f)
apply_style()
W, H = 180, 104
norm = LogNorm(0.1, 10)
for white in (False, True):
    fig = plt.figure(figsize=(W * MM, H * MM))
    ink = '#FFFFFF' if white else INK; arm_col = ARM_WHITE if white else ARM; lo = '#3A3A3A' if white else '#F2F2F2'
    for i, (key, arm) in enumerate(KEYS):
        x = 8 + i * 57
        ax = ax_mm(fig, x, 8, 52, 26, H, projection='mollweide')
        hi_c = tuple(np.array(to_rgb(ARM[arm])) + (1 - np.array(to_rgb(ARM[arm]))) * 0.75) if white else shade(ARM[arm], 0.45)
        cm = LinearSegmentedColormap.from_list(arm, [lo, ARM[arm], hi_c])   # white twin: dark -> arm -> light (dense = bright)
        ax.pcolormesh(lon_e, lat_e, np.clip(Hh[arm].T, 0.1, 10), cmap=cm, norm=norm, shading='flat', rasterized=True)
        ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        for yy in (-60, -30, 0, 30, 60):
            ax.plot(np.linspace(-np.pi, np.pi, 200), np.full(200, np.radians(yy)), color='#FFFFFF', lw=LW['guide'], alpha=0.8)
        for xx in (-120, -60, 0, 60, 120):
            ax.plot(np.full(200, np.radians(xx)), np.linspace(-np.pi / 2, np.pi / 2, 200), color='#FFFFFF', lw=LW['guide'], alpha=0.8)
        ax.spines['geo'].set_edgecolor(ink); ax.spines['geo'].set_linewidth(LW['axis'])
        text_mm(fig, x + 26, 4.5, NAME[arm], H, size=FS['axis'], ha='center', color=arm_col[arm])
        cax = ax_mm(fig, x + 14, 37, 24, 1.8, H)
        cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cm), cax=cax, orientation='horizontal')
        cb.set_ticks([0.1, 1, 10]); cb.set_ticklabels(['0.1×', '1×', '10×']); cb.outline.set_linewidth(LW['axis']); cb.outline.set_edgecolor(ink)
        cax.minorticks_off(); cax.tick_params(width=LW['tick'], length=1.5, colors=ink, labelsize=FS['tick'])
    text_mm(fig, 4, 9, 'extracellular', H, va='center', color=ink); text_mm(fig, 4, 33, 'G protein', H, va='center', color=ink)
    text_mm(fig, 90, 43, 'particles relative to a uniform distribution', H, ha='center', va='center', color=ink)
    text_mm(fig, 0.2, 2, 'A', H, size=FS['panel'], fontweight='bold', va='top', color=ink)
    # ---- B: view-angle profile ----
    bx = ax_mm(fig, 16, 54, 112, 38, H)
    bx.axvspan(-30, 30, color=('#3A3A3A' if white else '#EBEBEB'), lw=0, zorder=0)
    bx.axhline(1, color=ink, lw=LW['guide'], ls=(0, (1, 1.5)), zorder=1)
    for key, arm in KEYS:
        la, pr = PROF[arm]; bx.plot(la, pr, color=arm_col[arm], lw=LW['emphasis'], zorder=3)
    bx.set_xlim(-90, 90); bx.set_xticks([-90, -60, -30, 0, 30, 60, 90]); bx.set_ylim(0, 2.05); bx.set_yticks([0, 0.5, 1, 1.5, 2]); despine(bx, offset_pt=0)
    for sp in bx.spines.values(): sp.set_color(ink)
    bx.tick_params(colors=ink)
    bx.set_xlabel('view angle above the membrane plane (°)', color=ink); bx.set_ylabel('particles vs uniform', color=ink)
    bx.text(0, bx.get_ylim()[1] * 0.97, 'side views', ha='center', va='top', fontsize=FS['label'], color=ink)
    bx.text(-88, bx.get_ylim()[1] * 0.97, 'from G protein', ha='left', va='top', fontsize=FS['label'], color=ink)
    bx.text(88, bx.get_ylim()[1] * 0.97, 'from extracellular', ha='right', va='top', fontsize=FS['label'], color=ink)
    # numbers per arm
    text_mm(fig, 152, 56, 'side', H, ha='right', color=ink); text_mm(fig, 166, 56, 'top/bottom', H, ha='right', color=ink); text_mm(fig, 178, 56, 'SCF', H, ha='right', color=ink)
    for i, (key, arm) in enumerate(KEYS):
        o = OR[key][OR[key]['chosen']]; yy = 61 + i * 5
        text_mm(fig, 133, yy, NAME[arm], H, va='center', color=arm_col[arm])
        text_mm(fig, 152, yy, f"{100 * o['frac_side_lt30']:.0f}%", H, ha='right', va='center', color=arm_col[arm])
        text_mm(fig, 166, yy, f"{100 * o['frac_top_ge60']:.0f}%", H, ha='right', va='center', color=arm_col[arm])
        text_mm(fig, 178, yy, f"{o['scf']:.2f}", H, ha='right', va='center', color=arm_col[arm])
    text_mm(fig, 0.2, 50, 'B', H, size=FS['panel'], fontweight='bold', va='top', color=ink)
    # representative views (figs/particles/views_render.py), same order as the x-axis of B
    for j, (nm, lab) in enumerate((('view_gprotein', 'from G protein'), ('view_side', 'side view'), ('view_extracellular', 'from extracellular'))):
        vx = 132.5 + j * 15
        image_mm(fig, f'{E}/figs/particles/panels/{nm}{"_white" if white else ""}.png', vx, 73, 12, 12, H)
        image_mm(fig, f'{E}/figs/particles/panels/{nm}_proj.png', vx, 86, 12, 12, H)   # matched 2D projection
        text_mm(fig, vx + 6, 99.5, lab, H, ha='center', va='top', color=ink)
    base = f'{E}/figs/particles/orientations' + ('_white' if white else '')
    fig.savefig(base + '.pdf', transparent=True, dpi=1200); fig.savefig(base + '.svg', transparent=True, dpi=1200); _svg_font(base + '.svg')
    fig.savefig(base + '_preview.png', transparent=True, dpi=600); plt.close(fig)
print({a: round(float(h.max()), 1) for a, h in Hh.items()})
