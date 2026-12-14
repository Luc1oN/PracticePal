#!/usr/bin/env python3
"""Fix the 35 court diagrams the December 2026 diagram check flagged
(drills/diagram-audit.json). Each fix keeps the players and kit of the
original and redraws only what the check found wrong: a serve bouncing on
the server's own side, a ball landing before the player moves to it, a
returner charging a serve, a hit and a sprint in the same step, kit the
set-up names but the diagram leaves out, or a pattern shown only in part.

    python3 fix_diagrams_audit.py current.json fixed.json

current.json is {slug: court_diagram} as stored in the database; fixed.json
gets the corrected diagrams, ready to write back to drills.court_diagram.
Court space: x 0..1 across the doubles court, y 0..1 along it, net y 0.5,
service lines y 0.231 and 0.769, 1 m is about 0.09 in x and 0.042 in y.
"""
import copy, json, sys


def B(frm, to, step): return {'from': frm, 'to': to, 'style': 'ball', 'step': step}
def F(frm, to, step): return {'from': frm, 'to': to, 'style': 'feed', 'step': step}
def M(frm, to, step): return {'from': frm, 'to': to, 'style': 'movement', 'step': step}


MACHINE = [0.5, 0.03]

# slug -> (what changed, edit). An edit takes a copy of the diagram and
# returns it changed; most replace the paths, a few add missing kit.
FIXES = {}


def fix(slug, note):
    def wrap(fn):
        FIXES[slug] = (note, fn)
        return fn
    return wrap


def two_ball_machine(d, a, a_at, b, b_at, back):
    """Machine drills: ball, hit, recover in its own step, then the next ball
    with the hitter moving to meet it, so no ball lands on an empty court."""
    d['paths'] = [
        F(MACHINE, a, 1), M('P1', a_at, 1), B('P1', back[0], 2), M('P1', 'P1', 3),
        F(MACHINE, b, 4), M('P1', b_at, 4), B('P1', back[1], 5), M('P1', 'P1', 6),
    ]
    return d


@fix('ball-machine-six-deep-balls-hold-the-baseline',
     'The hitter now recovers to the centre before the machine sends the next ball, then moves across to meet it.')
def _(d): return two_ball_machine(d, [0.68, 0.9], [0.66, 0.95], [0.32, 0.9], [0.34, 0.95], [[0.5, 0.05], [0.5, 0.05]])


@fix('ball-machine-take-it-on-the-rise',
     'The hitter now walks back to the start spot before the next ball, then steps across to take it on the rise.')
def _(d): return two_ball_machine(d, [0.62, 0.88], [0.6, 0.92], [0.38, 0.88], [0.4, 0.92], [[0.5, 0.05], [0.5, 0.05]])


@fix('ball-machine-random-split-step-on-every-release',
     'The hitter now recovers to the centre mark before the next release, then moves to the ball as it travels.')
def _(d): return two_ball_machine(d, [0.78, 0.9], [0.76, 0.94], [0.25, 0.85], [0.27, 0.9], [[0.5, 0.06], [0.5, 0.06]])


@fix('short-ball-attack-step-in-and-drive-deep',
     'The two short-ball cones now sit a metre inside the service line, nearer the net, where the feed bounces.')
def _(d):
    d['equipment'] = [e for e in d['equipment'] if e['type'] != 'cone'] + [
        {'type': 'cone', 'x': 0.65, 'y': 0.727}, {'type': 'cone', 'x': 0.35, 'y': 0.727}]
    d['paths'] = [F('F', [0.65, 0.727], 1), M('P1', [0.68, 0.77], 1),
                  B('P1', [0.75, 0.05], 2), M('P1', 'P1', 3)]
    return d


@fix('five-ball-pattern-cross-cross-line-cross-finish',
     'All five balls are now shown: cross, cross, line, cross, then the short finish to a service-box cone, with a recovery to the centre mark before each feed.')
def _(d):
    feeds = [([0.72, 0.9], [0.7, 0.94], [0.22, 0.08]),   # forehand, cross
             ([0.7, 0.88], [0.68, 0.92], [0.24, 0.1]),   # forehand, cross
             ([0.28, 0.9], [0.3, 0.94], [0.2, 0.1]),     # backhand, line
             ([0.3, 0.88], [0.32, 0.92], [0.78, 0.08]),  # backhand, cross
             ([0.5, 0.72], [0.52, 0.76], [0.69, 0.36])]  # short, finish
    d['paths'] = []
    for i, (feed, at, shot) in enumerate(feeds):
        s = i * 3 + 1
        d['paths'] += [F('F', feed, s), M('P1', at, s), B('P1', shot, s + 1), M('P1', 'P1', s + 2)]
    return d


@fix('toss-and-catch-on-the-spot',
     'The server now stands a metre behind the service line with the hoop a racket length in front, and two tosses drop into the hoop before the finishing swing.')
def _(d):
    d['players'][0].update(x=0.69, y=0.81)
    for e in d['equipment']:
        if e['type'] == 'hoop': e.update(x=0.74, y=0.765)
        if e['type'] == 'ball basket': e.update(x=0.6, y=0.82)
    d['paths'] = [F('P1', [0.74, 0.765], 1), F('P1', [0.74, 0.765], 2), B('P1', [0.4, 0.42], 3)]
    return d


@fix('serve-and-return-points-in-the-boxes',
     'Added the two centre-line cones at the service lines, so all six cones in the set-up are drawn.')
def _(d):
    d['equipment'] = d['equipment'][:4] + [{'type': 'cone', 'x': 0.5, 'y': 0.769}, {'type': 'cone', 'x': 0.5, 'y': 0.231}] + d['equipment'][4:]
    return d


@fix('return-neutraliser-deep-middle-off-the-kick-serve',
     "The kick serve now bounces deep in the returner's service box, and the returner steps in to take it high and send it deep down the middle.")
def _(d):
    d['paths'] = [B('P1', [0.66, 0.7], 1), M('P2', [0.7, 0.95], 1),
                  B('P2', [0.5, 0.05], 2), M('P2', 'P2', 3)]
    return d


@fix('return-on-the-rise-from-inside-the-baseline',
     "The serve now bounces in the returner's deuce box, and the returner's starting throwdown a metre inside the baseline is drawn.")
def _(d):
    d['equipment'].append({'type': 'throwdown', 'x': 0.72, 'y': 0.958})
    d['paths'] = [B('P1', [0.66, 0.7], 1), M('P2', [0.71, 0.88], 1),
                  B('P2', [0.3, 0.06], 2), M('P2', 'P2', 3)]
    return d


@fix('return-plus-one-take-the-middle',
     "The serve now bounces in the returner's box; the server's next ball lands short, inside the service line, and the returner moves in to attack it.")
def _(d):
    d['paths'] = [B('P1', [0.66, 0.7], 1), M('P2', [0.7, 0.95], 1),
                  B('P2', [0.5, 0.05], 2),
                  B('P1', [0.6, 0.7], 3), M('P2', [0.62, 0.75], 3),
                  B('P2', [0.2, 0.08], 4), M('P2', 'P2', 5)]
    return d


@fix('chip-return-short-cross-court-against-serve-and-volley',
     "The serve now bounces in the returner's deuce box while the server follows it in; the returner chips to the hoop and moves to cover the volley.")
def _(d):
    d['paths'] = [B('P1', [0.66, 0.7], 1), M('P1', [0.4, 0.33], 1), M('P2', [0.7, 0.95], 1),
                  B('P2', [0.19, 0.44], 2), M('P1', [0.25, 0.42], 2),
                  B('P1', [0.5, 0.9], 3), M('P2', [0.53, 0.93], 3),
                  M('P1', 'P1', 4), M('P2', 'P2', 4)]
    return d


@fix('return-anticipation-read-the-toss',
     'The returner now moves out wide for the slice serve, recovers, then moves to the T serve before returning each.')
def _(d):
    d['paths'] = [B('P1', [0.85, 0.72], 1), M('P2', [0.9, 0.97], 1),
                  B('P2', [0.3, 0.06], 2), M('P2', 'P2', 3),
                  B('P1', [0.53, 0.74], 4), M('P2', [0.59, 0.98], 4),
                  B('P2', [0.5, 0.06], 5), M('P2', 'P2', 6)]
    return d


@fix('serve-and-recover-the-two-ball-serve',
     "The server now moves to the backhand corner while the feeder's deep ball is travelling, so they arrive together.")
def _(d):
    d['paths'] = [B('P1', [0.3, 0.32], 1),
                  F('F', [0.25, 0.92], 2), M('P1', [0.28, 0.96], 2),
                  B('P1', [0.5, 0.05], 3), M('P1', 'P1', 4)]
    return d


@fix('serve-under-fatigue-ten-after-the-shuttle',
     'After the deuce-box serve the server now moves across to the ad side of the centre mark, so the ad-box serve goes diagonally.')
def _(d):
    d['paths'] = [M('P1', [0.5, 0.55], 1), M('P1', 'P1', 2),
                  B('P1', [0.3, 0.32], 3), M('P1', [0.46, 1.03], 4),
                  B('P1', [0.7, 0.32], 5)]
    return d


@fix('return-stance-switch-blocked-backhand-full-forehand',
     'The returner now moves to each serve: across to the backhand for the first serve down the T, then out to the forehand for the wide second serve, recovering in between.')
def _(d):
    d['paths'] = [B('P1', [0.55, 0.72], 1), M('P2', [0.6, 0.97], 1),
                  B('P2', [0.5, 0.06], 2), M('P2', 'P2', 3),
                  B('P1', [0.84, 0.7], 4), M('P2', [0.86, 0.97], 4),
                  B('P2', [0.3, 0.06], 5), M('P2', 'P2', 6)]
    return d


@fix('return-reaction-serves-from-the-service-line',
     'The returner now recovers to the centre before the second serve, then moves to it as it travels.')
def _(d):
    d['paths'] = [B('P1', [0.7, 0.7], 1), M('P2', [0.65, 0.98], 1),
                  B('P2', [0.3, 0.15], 2), M('P2', 'P2', 3),
                  B('P1', [0.3, 0.7], 4), M('P2', [0.35, 0.98], 4),
                  B('P2', [0.7, 0.15], 5), M('P2', 'P2', 6)]
    return d


@fix('volley-footwork-step-across-on-each-volley',
     'The volleyer now steps onto the left throwdown for the forehand and the right one for the backhand, as the set-up says, and recovers before each toss.')
def _(d):
    d['paths'] = [F('F', [0.56, 0.58], 1), M('P1', [0.47, 0.57], 1),
                  B('P1', 'F', 2), M('P1', 'P1', 3),
                  F('F', [0.44, 0.58], 4), M('P1', [0.53, 0.57], 4),
                  B('P1', 'F', 5), M('P1', 'P1', 6)]
    return d


@fix('poach-volley-cross-the-middle-on-the-feed',
     'The cross-court drive now ends at the volleyer at the centre-line cone, where the poach is made.')
def _(d):
    d['paths'] = [F('F', [0.51, 0.61], 1), M('P1', [0.52, 0.6], 1),
                  B('P1', [0.69, 0.36], 2), M('P1', 'P1', 3)]
    return d


@fix('ready-position-and-split-step-on-the-toss',
     "Added the throwdown under the hitter's starting spot.")
def _(d):
    d['equipment'].append({'type': 'throwdown', 'x': 0.5, 'y': 0.77})
    return d


@fix('balance-hold-after-contact',
     "Added the throwdown under the hitter's starting spot.")
def _(d):
    d['equipment'].append({'type': 'throwdown', 'x': 0.7, 'y': 0.77})
    return d


@fix('random-feed-full-court-coverage-everything-cross-court',
     'The hitter now recovers towards the centre first, then moves to the short feed while it travels.')
def _(d):
    d['paths'] = [F('F', [0.8, 0.9], 1), M('P1', [0.78, 0.94], 1),
                  B('P1', [0.25, 0.06], 2), M('P1', [0.55, 0.93], 3),
                  F('F', [0.3, 0.7], 4), M('P1', [0.32, 0.74], 4),
                  B('P1', [0.75, 0.06], 5), M('P1', 'P1', 6)]
    return d


@fix('approach-transition-three-steps-then-split',
     "The split-step throwdown now sits where the player lands after three steps in, about three metres inside the service line. The set-up text still says 'on the near service line'.")
def _(d):
    for e in d['equipment']:
        if e['type'] == 'throwdown': e.update(x=0.65, y=0.63)
    d['paths'] = [F('F', [0.7, 0.72], 1), M('P1', [0.7, 0.75], 1),
                  B('P1', [0.75, 0.06], 2), M('P1', [0.65, 0.62], 2),
                  F('F', [0.55, 0.6], 3), M('P1', [0.58, 0.6], 3),
                  B('P1', [0.3, 0.1], 4), M('P1', 'P1', 5)]
    return d


@fix('defence-to-offence-reset-then-attack',
     'The hitter now recovers first, then moves in to the short ball while it travels.')
def _(d):
    d['paths'] = [F('F', [0.88, 0.96], 1), M('P1', [0.86, 0.98], 1),
                  B('P1', [0.4, 0.06], 2), M('P1', [0.55, 0.94], 3),
                  F('F', [0.35, 0.7], 4), M('P1', [0.36, 0.73], 4),
                  B('P1', [0.78, 0.06], 5), M('P1', 'P1', 6)]
    return d


@fix('doubles-serve-and-volley-with-the-poach-signal',
     'The net player now intercepts the return as it crosses, and the server switches across to cover the side the net player has left.')
def _(d):
    d['paths'] = [B('P1', [0.3, 0.32], 1), M('P1', [0.6, 0.7], 1), M('P3', [0.3, 0.05], 1),
                  B('P3', [0.56, 0.61], 2), M('P2', [0.54, 0.6], 2), M('P1', [0.34, 0.68], 2),
                  B('P2', [0.72, 0.3], 3),
                  M('P1', 'P1', 4), M('P2', 'P2', 4), M('P3', 'P3', 4)]
    return d


@fix('run-around-forehand-or-neutral-backhand-decide-by-ball-height',
     'The player now recovers to the centre mark before the second feed, then moves to it as it travels.')
def _(d):
    d['paths'] = [F('F', [0.3, 0.9], 1), M('P1', [0.22, 0.94], 1),
                  B('P1', [0.78, 0.06], 2), M('P1', 'P1', 3),
                  F('F', [0.29, 0.91], 4), M('P1', [0.33, 0.94], 4),
                  B('P1', [0.5, 0.05], 5), M('P1', 'P1', 6)]
    return d


@fix('sneak-attack-approach-off-the-deep-ball',
     'Player B now runs to the approach ball in the far corner and plays the passing shot from there.')
def _(d):
    d['paths'] = [B('P1', 'P2', 1),
                  B('P2', [0.7, 0.92], 2), M('P1', [0.7, 0.9], 2),
                  B('P1', [0.75, 0.06], 3), M('P1', [0.65, 0.6], 3), M('P2', [0.75, 0.06], 3),
                  B('P2', [0.62, 0.61], 4),
                  B('P1', [0.2, 0.1], 5),
                  M('P1', 'P1', 6), M('P2', 'P2', 6)]
    return d


@fix('two-cross-one-line',
     'Player A now hits two cross-court balls before the down-the-line ball, with B returning each one to A.')
def _(d):
    d['paths'] = [B('P2', 'P1', 1),
                  B('P1', [0.3, 0.12], 2), B('P2', [0.7, 0.9], 3),
                  B('P1', [0.3, 0.1], 4), B('P2', [0.7, 0.9], 5),
                  B('P1', [0.82, 0.1], 6), M('P2', [0.82, 0.1], 6),
                  M('P1', [0.5, 0.95], 7)]
    return d


@fix('serve-and-return-depth-ladder',
     'The returner now stays behind the baseline and returns from there instead of running into the service box.')
def _(d):
    d['paths'] = [B('P1', [0.36, 0.3], 1), B('P2', [0.7, 0.9], 2)]
    return d


@fix('second-serve-only-points',
     'The returner now stays behind the baseline, shuffling a step to line up with the serve, then covers the next ball.')
def _(d):
    d['paths'] = [B('P1', [0.42, 0.28], 1), M('P2', [0.38, 0.07], 1),
                  B('P2', [0.72, 0.88], 2), M('P1', [0.72, 0.88], 2),
                  B('P1', [0.2, 0.1], 3), M('P2', [0.22, 0.09], 3)]
    return d


@fix('short-ball-approach-and-close',
     'The volleyer now closes across to the passing shot in the same step it is played, and volleys it away.')
def _(d):
    d['paths'] = [B('P2', [0.6, 0.68], 1), M('P1', [0.62, 0.72], 1),
                  B('P1', [0.85, 0.08], 2), M('P1', [0.66, 0.6], 2), M('P2', [0.85, 0.08], 2),
                  B('P2', [0.36, 0.6], 3), M('P1', [0.38, 0.6], 3),
                  B('P1', [0.18, 0.12], 4)]
    return d


@fix('corner-to-corner-chase',
     "The first ball now goes to the runner's forehand corner, and the runner recovers to the centre mark in its own step after each shot.")
def _(d):
    d['paths'] = [B('P1', [0.18, 0.1], 1), M('P2', [0.21, 0.08], 1),
                  B('P2', [0.5, 0.9], 2), M('P2', 'P2', 3),
                  B('P1', [0.82, 0.1], 4), M('P2', [0.79, 0.08], 4),
                  B('P2', [0.5, 0.9], 5), M('P2', 'P2', 6)]
    return d


@fix('figure-eight-rally',
     'Player A now runs back across to the deuce corner for the last down-the-line ball.')
def _(d):
    d['paths'] = [B('P1', [0.28, 0.1], 1),
                  B('P2', [0.28, 0.9], 2), M('P1', [0.3, 0.92], 2),
                  B('P1', [0.72, 0.1], 3), M('P2', [0.72, 0.08], 3),
                  B('P2', [0.72, 0.9], 4), M('P1', [0.72, 0.93], 4)]
    return d


@fix('alley-bonus-doubles',
     'The returner now moves wide behind the baseline for the wide serve instead of running into the box; the net volley is the alley winner, into the far alley away from both returners.')
def _(d):
    d['paths'] = [B('P1', [0.16, 0.3], 1), M('P3', [0.14, 0.08], 1),
                  B('P3', [0.4, 0.7], 2),
                  B('P2', [0.93, 0.22], 3)]
    return d


@fix('first-strike-handicap-duel',
     'The returner now moves wide behind the baseline for the wide serve, and the server hits the next ball into the open court.')
def _(d):
    d['paths'] = [B('P1', [0.2, 0.3], 1), M('P2', [0.1, 0.06], 1),
                  B('P2', [0.6, 0.86], 2), M('P1', [0.6, 0.88], 2),
                  B('P1', [0.84, 0.14], 3)]
    return d


@fix('three-corner-recovery-grind',
     'All three corners are now played in order: deuce corner, ad corner, then the short ball, each returned down the middle with a recovery through the centre mark.')
def _(d):
    d['paths'] = []
    for i, (ball, at) in enumerate([([0.82, 0.9], [0.82, 0.92]), ([0.18, 0.9], [0.18, 0.92]), ([0.6, 0.66], [0.6, 0.7])]):
        s = i * 3 + 1
        d['paths'] += [B('P2', ball, s), M('P1', at, s), B('P1', [0.5, 0.12], s + 1), M('P1', 'P1', s + 2)]
    return d


def main(src, out):
    current = json.load(open(src))
    missing = set(FIXES) - set(current)
    assert not missing, f'not in {src}: {sorted(missing)}'
    fixed = {}
    for slug, (note, edit) in FIXES.items():
        fixed[slug] = {'note': note, 'court_diagram': edit(copy.deepcopy(current[slug]))}
    json.dump(fixed, open(out, 'w'), indent=1, ensure_ascii=False)
    print(f'{len(fixed)} diagrams fixed -> {out}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
