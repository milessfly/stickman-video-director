"""Snake-oil film: 9-shot painted-world scene for the B6 production engine.

Story: Clark Stanley, the Rattlesnake King, sells miracle snake oil until
federal agents open his bottles. Portrait 720x1280, 30 fps, 56.0 s.

Directed elements: per-shot painted plates (1215x2160 overscan), keyed camera
moves, contact-timed bottle/paper handoffs, expression beats, idle sway/bob,
painted VFX foregrounds (sparkles, drips, coins) through the compositor's
declared foreground slot.
"""
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 720, 1280
FPS = 30
DURATION = 56.0
KU = 1.47          # painted pixels per local unit at camera zoom 1.0
BASE = Path(__file__).resolve().parent

SHOTS = [
    dict(id='hook', start=0.0, end=7.82, plate='town', cast=['slick'],
         cam=[(0.0, 607, 1120, 0.92), (7.5, 650, 1160, 1.02)]),
    dict(id='claim', start=7.82, end=17.91, plate='town', cast=['slick'],
         cam=[(7.82, 707, 1180, 1.24), (13.0, 697, 1190, 1.30), (17.91, 692, 1180, 1.26)]),
    dict(id='sale', start=17.91, end=22.55, plate='town', cast=['farmer', 'slick'],
         cam=[(17.91, 562, 1205, 1.02), (22.55, 577, 1215, 1.08)]),
    dict(id='riches', start=22.55, end=28.04, plate='stage', cast=['slick'],
         cam=[(22.55, 607, 1150, 1.06), (28.04, 577, 1190, 1.16)]),
    dict(id='seizure', start=28.04, end=35.58, plate='apothecary', cast=['doc'],
         cam=[(28.04, 607, 1210, 1.10), (35.58, 572, 1240, 1.24)]),
    dict(id='reveal', start=35.58, end=38.07, plate='apothecary', cast=['doc'],
         cam=[(35.58, 602, 1260, 1.34), (38.07, 602, 1265, 1.40)]),
    dict(id='recipe', start=38.07, end=44.13, plate='apothecary', cast=['doc'],
         cam=[(38.07, 597, 1250, 1.26), (44.13, 582, 1230, 1.18)]),
    dict(id='fine', start=44.13, end=46.77, plate='town', cast=['doc', 'slick'],
         cam=[(44.13, 562, 1210, 1.06), (46.77, 572, 1220, 1.12)]),
    dict(id='outro', start=46.77, end=56.001, plate='town', cast=['doc', 'slick'],
         cam=[(46.77, 575, 1130, 1.10), (51.0, 615, 1120, 0.92), (56.0, 618, 1115, 0.90)]),
]

# feet anchor (plate pixels), view, mirror (1 = as drawn, -1 = reflected)
STAGING = {
    'hook': {'slick': (702, 1660, 'front', 1)},
    'claim': {'slick': (702, 1660, 'front', 1)},
    'sale': {'slick': (647, 1630, 'front', 1), 'farmer': (292, 1638, 'three_quarter', 1)},
    'riches': {'slick': (632, 1640, 'front', 1)},
    'seizure': {'doc': (552, 1638, 'three_quarter', 1)},
    'reveal': {'doc': (552, 1638, 'front', 1)},
    'recipe': {'doc': (552, 1638, 'front', 1)},
    'fine': {'slick': (347, 1630, 'front', 1), 'doc': (702, 1632, 'three_quarter', -1)},
    'outro': {'slick': (470, 1635, 'front', 1), 'doc': (800, 1632, 'three_quarter', -1)},
}

# pre-contact approaches: actor glides his hand from rest to the grip before
# the contact timeline hands him ownership (mirrors the authored-fixture pattern)
PRECONTACT = {
    'farmer': dict(t0=18.2, t1=19.6, timeline='bottle_sale', side='right'),
    'slick': dict(t0=44.4, t1=45.15, timeline='paper_fine', side='right'),
}
# release recovery: retract waypoint glides the arm smoothly back to rest
RELEASE = {
    'slick': dict(t0=20.55, t1=21.45, side='left'),
    'doc': dict(t0=45.95, t1=46.55, side='right'),
}

EXPRESSIONS = {
    'slick': [(0.0, None), (12.4, 'sly'), (17.91, None), (22.55, 'proud'), (28.04, None),
              (46.3, 'worry')],
    'doc': [(28.04, None), (34.6, 'flat'), (35.58, 'gasp'), (38.4, 'flat'), (41.6, 'idea'),
            (44.13, None)],
    'farmer': [(17.91, None), (21.2, 'doubt')],
}

# free-arm gestures: (t0, actor, side, action, t_peak, t1) — out and back,
# never on a contact arm. The phase rises to the peak pose then returns to rest.
GESTURES = [
    (10.2, 'slick', 'right', 'reach', 11.2, 12.2),
    (41.9, 'doc', 'left', 'reach', 42.9, 43.6),
]


def smooth(u):
    u = float(np.clip(u, 0.0, 1.0))
    return u * u * (3 - 2 * u)


def keyed(t, keys):
    if t <= keys[0][0]:
        return np.array(keys[0][1:], float)
    if t >= keys[-1][0]:
        return np.array(keys[-1][1:], float)
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            u = smooth((t - a[0]) / (b[0] - a[0]))
            return np.array(a[1:], float) * (1 - u) + np.array(b[1:], float) * u
    return np.array(keys[-1][1:], float)


_CACHE = {}


def _load(c):
    key = str(c.base) + c.fingerprint
    if key in _CACHE:
        return _CACHE[key]
    rt = c.puppet_runtime
    plates = {n: Image.open(BASE / 'art' / f'{n}.png').convert('RGBA')
              for n in ('town', 'stage', 'apothecary')}
    props = {n: Image.open(BASE / 'art' / f'{n}.png').convert('RGBA')
             for n in ('bottle', 'paper', 'sparkle', 'drips', 'coins')}
    puppets = {aid: rt.Puppet(c.character_packages[aid], 'front', aid)
               for aid in ('slick', 'doc', 'farmer')}

    def hand(aid, view, side, action, feet, mirror=1):
        p = puppets[aid]
        p.set_view(view, allow_cut=True)
        arm = p.character.views[view].arms[side]
        wrist = rt.forward_kinematics(arm, rt.PoseLibrary.sample(arm, action, 1.0))[2]
        return [feet[0] + wrist[0] * KU * (1 if mirror == 1 else -1),
                feet[1] + wrist[1] * KU]

    sf = STAGING['sale']['slick'][:2]
    ff = STAGING['sale']['farmer'][:2]
    rf = STAGING['riches']['slick'][:2]
    d1 = STAGING['seizure']['doc'][:2]
    d2 = STAGING['reveal']['doc'][:2]
    dcf = STAGING['fine']['doc'][:2]
    sfin = STAGING['fine']['slick'][:2]
    sout = STAGING['outro']['slick'][:2]
    doc_out = STAGING['outro']['doc'][:2]

    slick_hook = hand('slick', 'front', 'left', 'offer', STAGING['hook']['slick'][:2])
    slick_sale = hand('slick', 'front', 'left', 'offer', sf)
    farmer_recv = hand('farmer', 'three_quarter', 'right', 'receive', ff)
    sale_mid = [(slick_sale[0] + farmer_recv[0]) / 2, (slick_sale[1] + farmer_recv[1]) / 2 + 3]
    slick_rich = hand('slick', 'front', 'left', 'offer', rf)
    doc_exam = hand('doc', 'three_quarter', 'right', 'offer', d1)
    doc_tilt = hand('doc', 'front', 'right', 'offer', d2)
    doc_give = hand('doc', 'three_quarter', 'right', 'offer', dcf, -1)
    slick_recv = hand('slick', 'front', 'right', 'receive', sfin)
    slick_hold = hand('slick', 'front', 'right', 'receive', sout)
    doc_out_hold = hand('doc', 'three_quarter', 'right', 'offer', doc_out, -1)

    def pt(p, dy=0.0, ang=0.0):
        return [p[0], p[1] + dy, ang]

    bottle_hook = rt.ContactTimeline([
        dict(t0=0.0, t1=17.911, state='owner',
             holders=[dict(actor_id='slick', arm='left', grip=[0.5, 0.45])],
             paper_start=pt(slick_hook, 0.0, -6.0)),
    ], paper_size=(40, 78))
    bottle_sale = rt.ContactTimeline([
        dict(t0=17.91, t1=19.6, state='owner',
             holders=[dict(actor_id='slick', arm='left', grip=[0.357, 0.44])],
             paper_start=pt(sale_mid, 0.0)),
        dict(t0=19.6, t1=20.55, state='shared',
             holders=[dict(actor_id='slick', arm='left', grip=[0.357, 0.44]),
                      dict(actor_id='farmer', arm='right', grip=[0.643, 0.52])],
             paper_start=pt(sale_mid, 0.0)),
        dict(t0=20.55, t1=22.551, state='owner',
             holders=[dict(actor_id='farmer', arm='right', grip=[0.643, 0.52])],
             paper_start=pt(sale_mid, 0.0)),
    ], paper_size=(70, 78))
    bottle_riches = rt.ContactTimeline([
        dict(t0=22.55, t1=28.041, state='owner',
             holders=[dict(actor_id='slick', arm='left', grip=[0.5, 0.45])],
             paper_start=pt(slick_rich, 0.0, -6.0)),
    ], paper_size=(40, 78))
    bottle_doc = rt.ContactTimeline([
        dict(t0=28.04, t1=35.58, state='owner',
             holders=[dict(actor_id='doc', arm='right', grip=[0.5, 0.45])],
             paper_start=pt(doc_exam, 0.0), paper_end=pt(doc_tilt, 0.0)),
        dict(t0=35.58, t1=44.131, state='owner',
             holders=[dict(actor_id='doc', arm='right', grip=[0.5, 0.45])],
             paper_start=pt(doc_tilt, 0.0), paper_end=pt(doc_tilt, 0.0, -30.0)),
    ], paper_size=(40, 78))
    fine_mid = [(doc_give[0] + slick_recv[0]) / 2, (doc_give[1] + slick_recv[1]) / 2 + 2]
    paper_fine = rt.ContactTimeline([
        dict(t0=44.13, t1=45.15, state='owner',
             holders=[dict(actor_id='doc', arm='right', grip=[0.571, 0.5])],
             paper_start=pt(fine_mid, 0.0)),
        dict(t0=45.15, t1=45.95, state='shared',
             holders=[dict(actor_id='doc', arm='right', grip=[0.571, 0.5]),
                      dict(actor_id='slick', arm='right', grip=[0.429, 0.5])],
             paper_start=pt(fine_mid, 0.0)),
        dict(t0=45.95, t1=46.771, state='owner',
             holders=[dict(actor_id='slick', arm='right', grip=[0.429, 0.5])],
             paper_start=pt(fine_mid, 0.0)),
    ], paper_size=(84, 62))
    paper_outro = rt.ContactTimeline([
        dict(t0=46.77, t1=56.001, state='owner',
             holders=[dict(actor_id='slick', arm='right', grip=[0.5, 0.5])],
             paper_start=pt(slick_hold, 0.0), paper_end=pt(slick_hold, 0.0, -8.0)),
    ], paper_size=(84, 62))

    state = dict(rt=rt, plates=plates, props=props, puppets=puppets,
                 timelines=dict(bottle_hook=bottle_hook, bottle_sale=bottle_sale,
                                bottle_riches=bottle_riches, bottle_doc=bottle_doc,
                                paper_fine=paper_fine, paper_outro=paper_outro),
                 art_points=dict(slick_hook=slick_hook, slick_sale=slick_sale,
                                 farmer_recv=farmer_recv, slick_rich=slick_rich,
                                 doc_exam=doc_exam, doc_tilt=doc_tilt, doc_give=doc_give,
                                 slick_recv=slick_recv, slick_hold=slick_hold,
                                 doc_out_hold=doc_out_hold),
                 last_view={})
    _CACHE[key] = state
    return state


def _expr_at(aid, t):
    cur = None
    for tt, variant in EXPRESSIONS.get(aid, []):
        if t >= tt:
            cur = variant
    return cur


def _shot_at(t):
    for s in SHOTS:
        if s['start'] <= t < s['end']:
            return s
    return SHOTS[-1]


def _gesture_at(t):
    for t0, aid, side, action, tp, t1 in GESTURES:
        if t0 <= t < tp:
            return aid, side, action, smooth((t - t0) / (tp - t0))
        if tp <= t < t1:
            return aid, side, action, 1.0 - smooth((t - tp) / (t1 - tp))
    return None


def _timeline_at(t):
    if t < 17.91:
        return 'bottle_hook'
    if t < 22.55:
        return 'bottle_sale'
    if t < 28.04:
        return 'bottle_riches'
    if t < 44.13:
        return 'bottle_doc'
    if t < 46.77:
        return 'paper_fine'
    return 'paper_outro'


def _render(t, size, scale, c):
    st = _load(c)
    rt = st['rt']
    shot = _shot_at(t)
    frame_index = int(round(t * FPS))
    cx, cy, zoom = keyed(t, shot['cam'])
    z = zoom * scale
    M = np.array([[z, 0, size[0] / 2 - cx * z],
                  [0, z, size[1] / 2 - cy * z],
                  [0, 0, 1.0]])
    inv = np.linalg.inv(M)
    w, h = int(size[0]), int(size[1])

    # ---- background plate through the same camera (world = plate pixels)
    plate = st['plates'][shot['plate']]
    pw, ph = plate.size
    corners = [inv @ np.array([0, 0, 1.0]), inv @ np.array([w, 0, 1.0]),
               inv @ np.array([0, h, 1.0]), inv @ np.array([w, h, 1.0])]
    xs = [p[0] / p[2] for p in corners]
    ys = [p[1] / p[2] for p in corners]
    x0, y0 = min(xs), min(ys)
    span_x, span_y = max(xs) - x0, max(ys) - y0
    crop = plate.crop((max(0, int(x0)), max(0, int(y0)),
                       min(pw, int(x0 + span_x) + 2), min(ph, int(y0 + span_y) + 2)))
    bg = Image.new('RGBA', (w, h), (24, 18, 16, 255))
    bg.alpha_composite(crop.resize((w, h), Image.Resampling.BILINEAR)
                       if crop.size != (w, h) else crop)

    # ---- contact timeline for the held prop
    tl_name = _timeline_at(t)
    contact = rt.transform_contact(st['timelines'][tl_name].sample(min(t, DURATION - 0.01)), M)

    # ---- actors
    frames = []
    for aid in shot['cast']:
        fx, fy, view, mirror = STAGING[shot['id']][aid]
        p = st['puppets'][aid]
        if st['last_view'].get(aid) != view:
            p.set_view(view, allow_cut=True)
            st['last_view'][aid] = view
        # a planted body while holding keeps the contact arm inside its cone
        holding_now = bool(contact.targets.get(aid))
        bob = 0.0 if holding_now else 3.0 * np.sin(2 * np.pi * 0.45 * t + hash(aid) % 7)
        sway = (0.8 if holding_now else 2.2) * np.sin(2 * np.pi * 0.21 * t + hash(aid) % 5)
        feet_screen = M @ np.array([fx, fy + bob, 1.0])
        k = KU * zoom * scale
        placement = np.array([[k * mirror, 0, feet_screen[0] / feet_screen[2]],
                              [0, k, feet_screen[1] / feet_screen[2]],
                              [0, 0, 1.0]])
        targets = dict(contact.targets.get(aid, {}))
        holding = bool(targets)
        arm_actions = {}
        action, phase = 'rest', 1.0
        pc = PRECONTACT.get(aid)
        if pc and pc['t0'] <= t < pc['t1'] and not targets:
            # authored FK preparation in two continuous legs:
            # rest -> reach, then reach -> receive (all poses stay in range);
            # the contact timeline then applies a small bounded IK fix
            tp = pc['t0'] + (pc['t1'] - pc['t0']) * 0.45
            contact_side = pc['side']
            other = 'right' if contact_side == 'left' else 'left'
            arm_actions[other] = {'action': 'rest', 'phase': 1.0}
            if t < tp:
                action, phase = 'reach', smooth((t - pc['t0']) / (tp - pc['t0']))
            else:
                action, phase = 'receive', smooth((t - tp) / (pc['t1'] - tp))
        if holding:
            action, phase = 'reach', 1.0
            contact_side = next(iter(targets))
            other = 'right' if contact_side == 'left' else 'left'
            arm_actions[other] = {'action': 'rest', 'phase': 1.0}
        rel = RELEASE.get(aid)
        if rel and rel['t0'] <= t < rel['t1'] and not targets:
            u = smooth((t - rel['t0']) / (rel['t1'] - rel['t0']))
            arm_actions[rel['side']] = {'action': 'retract', 'phase': u}
        g = _gesture_at(t)
        if g and g[0] == aid and g[1] not in targets:
            arm_actions[g[1]] = {'action': g[2], 'phase': g[3]}
        shot_first_frame = int(np.ceil(shot['start'] * FPS - 1e-6))
        pose = p.pose(action=action, phase=phase, placement=placement,
                      wrist_targets=targets or None,
                      arm_actions=arm_actions or None,
                      head_variant=_expr_at(aid, t),
                      head_angle_deg=sway,
                      frame_index=frame_index,
                      allow_cut=(frame_index <= shot_first_frame))
        frames.append(pose)

    # ---- held prop
    art = st['props']['paper'] if tl_name in ('paper_fine', 'paper_outro') else st['props']['bottle']
    front_parts = {
        'bottle_hook': ('slick:arm:left:forearm',),
        'bottle_sale': ('slick:arm:left:forearm', 'farmer:arm:right:forearm'),
        'bottle_riches': ('slick:arm:left:forearm',),
        'bottle_doc': ('doc:arm:right:forearm',),
        'paper_fine': ('doc:arm:right:forearm', 'slick:arm:right:forearm'),
        'paper_outro': ('slick:arm:right:forearm',),
    }[tl_name]
    props = [rt.PropFrame(tl_name + '-prop', contact, art, front_limb_parts=front_parts)]

    # ---- painted VFX foreground layer (declared with matching occlusion matte)
    fx = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shot['id'] == 'riches':
        coins = st['props']['coins']
        cw = int(coins.width * 0.9 * zoom * scale)
        pos = M @ np.array([632, 1130, 1.0])
        fx.alpha_composite(coins.resize((cw, int(coins.height * cw / coins.width)),
                                        Image.Resampling.LANCZOS),
                           (int(pos[0] / pos[2] - cw / 2), int(pos[1] / pos[2] - cw / 2)))
        tw = (np.sin(2 * np.pi * 2.6 * t) + 1) / 2
        sp = st['props']['sparkle']
        for i, wp in enumerate([(502, 1050), (757, 1040)]):
            hit = (i % 2 == 0 and tw > 0.45) or (i % 2 == 1 and tw <= 0.45)
            if hit:
                ssize = int(64 * (0.6 + 0.4 * tw) * scale)
                pos = M @ np.array([wp[0], wp[1], 1.0])
                fx.alpha_composite(sp.resize((ssize, ssize), Image.Resampling.LANCZOS),
                                   (int(pos[0] / pos[2] - ssize / 2),
                                    int(pos[1] / pos[2] - ssize / 2)))
    if shot['id'] in ('reveal', 'recipe') and 35.9 < t < 42.5:
        alpha = 1.0 if t < 41.0 else max(0.0, (42.5 - t) / 1.5)
        state = st['timelines'][tl_name].sample(min(t, DURATION - 0.01))
        bx, by = state.paper_matrix[0, 2], state.paper_matrix[1, 2]
        dw = int(70 * zoom * scale)
        dh = int(114 * zoom * scale)
        tmp = st['props']['drips'].resize((dw, dh), Image.Resampling.LANCZOS)
        if alpha < 1.0:
            a = np.array(tmp)
            a[:, :, 3] = (a[:, :, 3] * alpha).astype('uint8')
            tmp = Image.fromarray(a, 'RGBA')
        pos = M @ np.array([bx, by, 1.0])
        top = pos[1] / pos[2] - dh / 2 - 4 * scale
        fx.alpha_composite(tmp, (int(pos[0] / pos[2] - dw / 2), int(top)))

    if fx.getextrema()[3][1] > 0:
        result = rt.render_scene((w, h), actors=frames, props=props, background=bg,
                                 foreground=fx, foreground_occlusion_mask=np.asarray(fx.split()[3]).copy(),
                                 frame_index=frame_index)
    else:
        result = rt.render_scene((w, h), actors=frames, props=props, background=bg,
                                 frame_index=frame_index)
    rt.validate_render_result(result, expected_actor_ids=set(shot['cast']))
    return result


def frame(t, context):
    return _render(t, (W, H), 1.0, context)


def draft_frame(t, context):
    size = context.viewport.size
    return _render(t, size, size[0] / W, context)
