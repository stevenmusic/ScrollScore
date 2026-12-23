# Timing nets: runtime contract
Files: tempo.json (2 TCNs, 11,782 params together), async.json (15,763 params), ref.py (executable definition, numpy only), golden.json. ref.py is normative where this text is brief.
Trained only on Pop1K7 (CC BY 4.0; credit "AILabs.tw Pop1K7, Hsiao et al. 2021, zenodo.org/records/13167761, CC BY 4.0, modified").
Cost for 3000 notes / 500 beats: about 47M (async) + 6M (tempo) multiply-adds.

## Weights
`{shape, scale[shape[0]], b64}`: signed int8, row-major; weight = int8 * scale[first index]. Biases are plain floats. Conv kernels [out,in,k], linear [out,in].
gelu(x)=0.5x(1+tanh(sqrt(2/pi)(x+0.044715x^3))); softplus(x)=log1p(exp(-|x|))+max(x,0).

## Shared input
Notes sorted by onset then pitch, same onset merged into one group (duplicate pitch: keep the louder). q = onset in 1/12 of a FELT beat (quarter in 4/4 and 3/4, dotted quarter in 6/8 and 12/8), so 8ths in 4/4 are 6 apart, 8ths in 6/8 are 4 apart. q=0 is the first downbeat (negative pickup: add whole bars first). bpm = felt beats per minute as notated. Use performance order (repeats unfolded), original key or transposed (little effect), no grace notes. beats_per_bar 4, 3 or 2. No durations or staves are used.
Trained on 4/4 only: 3/4 and 6/8 run and give plausible curves (golden.json) but their accuracy is NOT verified.

## Tempo (one value per felt beat from first_beat = floor(q0/12) to the last onset)
Beat b holds onsets with floor((q-12*first_beat)/12)=b. An onset exactly on the last beat line falls into the last beat (min(b,nb-1)). N = notes, "groups" = distinct onsets.
Empty beats inherit top/bottom/mean pitch from the previous beat. Melody proxy = highest note of a group if >= 60. All +-k beat windows are clipped at the ends.
Features, in order: 0 log2(1+groups)/2; 1 log2(1+notes)/3; 2 onset at q%12<=1; 3 onset at q%12>1; 4,5,6 top/bottom/mean pitch minus its song mean, /12; 7 melody onset in beat; 8 log2(1+notes below 60)/2; 9 gap from last group (before beat end) to next group, beats, max 4, /2-0.5; 10 time from that last group to beat end, max 4, -0.5; 11 log2(1+IOI of current melody note, max 8)/2; 12 log2(1+beat end minus melody onset, max 8)/2; 13 1-cosine(pitch-class counts of the 4 beats before, 4 beats from here; norms floored at 1); 14 mean of log2(1+groups) over next 8 beats minus previous 8; 15,16 same for mean pitch and top pitch, /12; 17-20 repetition at lag L,2L,4L,8L (L=4; 3 for 3/4; 4 for 2-beat bars): per beat |A&B|/max(|A|,|B|,1) with A = 24-bit set (pitch class, separate below/above 60) of this beat and B = the beat one lag earlier (0 if none), then sum over this and next 3 beats /4; 21-24 one-hot beat in bar (4/4: 0,1,2,3; 3/4: 0,1,3; 6/8: 0,2); 25,26 exp(-(nb-1-b)/4), /16; 27,28 exp(-b/4), /16; 29 b/nb; 30 log2(bpm/90); 31 top pitch change from previous beat /12, clipped +-2; 32,33 9-beat moving average (edge padded) of (log2(1+groups) - song mean) and of feature 4.
Net (each of 2): h = conv1x1(X) (i); for l=0..4, dilation d=1,2,4,8,16: h += conv1x1_p_l(gelu(conv3_c_l(h, dilation d, zero padding d))); o = conv1x1(h) (o). Average the two nets: out0 = log tempo relative to song median, out1 = same relative to a 33-beat trend (diagnostic), sigma = softplus(o2)+0.006.
Post: smooth out0 with [1,2,3,2,1]/9 (edge padded); subtract its median (last 16 beats excluded when nb>24); multiply by strength (1.0); clamp to [-0.10,+0.012]; forward pass y[b]<=y[b-1]+0.025; backward pass y[b]<=y[b+1]+0.04.
Use: speed multiplier exp(y[b]) at beat centre b+0.5, linear in between. Explicit rit./accel./fermata/a tempo in the score override it. Do not stack it on the app's end-of-song rule: take the slower of the two.
confidence per beat = |out0|/(|out0|+sigma); song_confidence = mean(out0^2)/(mean(out0^2)+mean(sigma^2)). sigma tracks real error size (see report), but it is typical error, not a probability.

## Asynchrony (call after the velocities are final; skip groups with a written arpeggio and groups of 1 note)
Hand split of a group with ascending pitches p (do not use staves; training used this rule): span>12 and largest adjacent gap>=5 -> split at that gap (first largest); else span>14 -> split at 60 if p[0]<60<=p[-1], else at the largest gap; else all notes are hand 1 if mean pitch>=60, otherwise hand 0.
T(d) = log2(1+min(d,48)/3), d in 1/12 beat; missing neighbour = 48.
Per-note features, in order: v/64-1; (v-max)/20; (v-v_top)/20; (v-mean)/20; (p-60)/24; (top-p)/24; (p-bottom)/24; is top; is bottom; min(n,10)/5-0.6; span/36; gap to next higher note min 24 /12 (0 if none); gap to next lower likewise; hand; same hand as top; hand size/3-0.7; hand span/12; top of hand; bottom of hand; rank in hand/(size-1); T(since previous group); T(to next group); T(since previous group containing this hand); T(to next group containing this hand); same pitch in previous group if <=6 units ago; (hand mean pitch - its mean in its previous group)/12 clipped +-2; sin, cos of 2pi*(q%12)/12; q%48==0 (use "first beat of bar" in other meters); q%12!=0; log2(bpm/90); (v - mean v of the other hand)/20 (0 if none).
Net: h=gelu(aX); g=mean over notes of h; o=c(gelu(b[h;g])). mu = 32*o0 ms (only differences inside a group mean anything), note sd s = 32*(softplus(o1)+0.02), hand sd = 32*softplus(mean of o2).
Offset = mean*mu + spread*(s*z_note + handsd*z_hand), z_note clipped +-2, z_hand = 0.5*AR(1, 0.85 per group) + sqrt(.75)*white, per hand. Subtract the highest note's value (top note stays on the grid; runs stay even), clip to +-min(25 ms, 25% of the time to the next group). Random numbers: mulberry32 + Box-Muller cosine branch in the exact call order of ref.py (needed only to match golden.json).
golden.json has inputs, features and outputs; expect agreement within 1e-3 (log tempo) and 0.02 ms.
