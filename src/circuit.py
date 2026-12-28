# -*- coding: utf-8 -*-
"""
Created on Mon Dec 28 01:25:23 2026

@author: balazs
"""

# -*- coding: utf-8 -*-
"""Measurement chain of the double membrane experiment.

Drawn at its printed size: 1 unit = 1 mm, text 8 pt. Include the PDF unscaled.
"""

import sketcher as s

s.initiate_canvas(dpi=300)

s.Circuit(r"""
  %%%%%%%%%% transducers, facing each other inside the cryostat %%%%%%%%%%
  % drive side: backplate - FS - SS,  detector side: SS - FS - backplate
  \coordinate (bp1) at (35.9,0);  \coordinate (fs1) at (46.9,0);  \coordinate (ss1) at (57.9,0);
  \coordinate (ss2) at (86.1,0);  \coordinate (fs2) at (97.1,0);  \coordinate (bp2) at (108.1,0);

  \draw[cryostat] (27,-15) rectangle (117,11);
  \node[above right, inner sep=0.8mm] at (27,11) {cryostat};
  \draw[housing] (28.5,-13) rectangle (65.3,8);
  \draw[housing] (78.7,-13) rectangle (115.5,8);

  \draw (bp1) to[C, l=$C_\mathrm{FS}$] (fs1) to[C, l=$C_\mathrm{SS}$] (ss1);
  \draw (ss2) to[C, l=$C_\mathrm{SS}$] (fs2) to[C, l=$C_\mathrm{FS}$] (bp2);
  \foreach \p in {bp1, fs1, ss1, ss2, fs2, bp2} \fill (\p) circle[radius=0.5];
  \foreach \p in {bp1, bp2} \node[electrode] at (\p) {brass\\backplate};
  \foreach \p in {ss1, ss2} \node[electrode] at (\p) {SS\\membrane};

  % three-wave mixing: first and second sound combine into the sidebands
  \draw[ss, wave] (66.4,4.2) -- (72,0);
  \draw[fs, wave] (66.4,-4.2) -- (72,0);
  \draw[fs, wave] (72,0) -- (78,0);
  \node[inner sep=0] at (72,-8.5) {$2f_1 \pm 2f_2$};

  % the FS membranes: grounded on the drive side, biased on the detector side
  \draw (fs1) -- (46.9,-18) node[ground] {};
  \draw (fs2) -- (97.1,-17) to[battery1, l_=70\,V] (97.1,-25) node[ground] {};
  \foreach \p in {fs1, fs2} \node[fill=white, inner sep=0.6mm] at (\p |- 0,-10.4) {FS membrane};

  %%%%%%%%%% drive %%%%%%%%%%
  \node[oscillator, anchor=center, xshift=1mm] (ch1) at (5,0) {};
  \node[oscillator, anchor=center, xshift=1mm] (ch2) at (5,-10) {};
  \draw[line width=0.6pt] (0,-14.5) rectangle (10,4.5);
  \node[below, inner sep=0.8mm, align=center] at (5,-14.5) {Rigol\\DG4000};
  \draw[fs] (ch1.east) -- (15,0) node[above left, black, inner xsep=0.4mm] {$f_1$} to[amp, color=black, l=$\times 10$] (24,0) -- (bp1);

  \node[oscillator, anchor=center, xshift=1mm] (gen) at (5,22.5) {};
  \draw[ss] (gen.east) -- (15,22.5) node[above left, black, inner xsep=0.4mm] {$f_2$} to[amp, color=black, l=$\times 10$] (24,22.5) -| (ss1);

  %%%%%%%%%% second sound readout %%%%%%%%%%
  \node[mix] (lockA) at (93.5,22.5) {};
  \node[lockin, anchor=north west]  (boxA) at (lockA.-45) {SR830 lock-in\\[-0.3mm]{\scriptsize 2nd harmonic}};
  \draw[ss, flow] (ss2) |- (lockA.west);

  %%%%%%%%%% first sound readout %%%%%%%%%%
  \node[splitter, anchor=in, scale=0.75] (split) at (155.5,0) {};
  \node[below, inner sep=0.8mm] at (split.south) {splitter};
  \draw[fs] (bp2) -- (118,0) to[amp, color=black, l=SR550] (127,0) -- (146,0)
            to[amp, color=black, l=SR560] (155,0) -- (split.in);
  \highpass{137,0}{130\,kHz}

  \node[mix] (lockB) at (166,22.5) {};
  \node[lockin, anchor=north east]  (boxB) at (lockB.-135) {SR844 lock-in\\[-0.3mm]{\scriptsize 2nd harmonic}};
  \draw[fs, flow] (split.out2) -- (166,0 |- split.out2) -- (lockB.south);

  \node[mix] (mixer) at (166,-21.5) {};
  \node[right, inner sep=0.8mm] at (mixer.south east) {LO};
  \draw[fs, flow] (split.out1) -- (166,0 |- split.out1) -- (mixer.north);
  \node[mix] (lockC) at (130.5,-21.5) {};
  \node[lockin, anchor=north east]  (boxC) at (lockC.-135) {SR830 lock-in\\[-0.3mm]{\scriptsize 2nd harmonic}};
  \draw[fs, flow] (mixer.west) -- (lockC.east);
  \lowpass{149,-21.5}{20\,kHz}

  \foreach \m in {lockA, lockB, lockC, mixer}
    \draw[line width=0.6pt] (\m.45) -- (\m.225)  (\m.135) -- (\m.315);

  %%%%%%%%%% references %%%%%%%%%%
  % second sound generator -> both SR830
  \draw[ss, ref] (gen.north) |- (93.5,31) coordinate (tap) -- (lockA.north);
  \draw[ss, ref, crossing] (tap) -| (lockC.north);
  \fill[sscolor] (tap) circle[radius=0.5];
  \node[above, inner sep=0.6mm] at (48,31) {sync $f_2$};
  % DG4000: sync of channel 1 -> SR844, channel 2 -> LO
  \draw[fs, ref] (0,0) -- (-3,0) |- (166,37) -- (lockB.north);
  \node[above, inner sep=0.6mm] at (48,37) {sync $f_1$};
  \draw[fs, ref] (ch2.east) -- (15,-10) |- (166,-34) -- (mixer.south);
  \node[above, inner sep=0.6mm] at (48,-34) {$2f_1$};
""", size=-2, preamble=r"""
  \usetikzlibrary{decorations.pathmorphing, positioning}
  \ctikzset{bipoles/length=7.5mm, bipole label style/.style={black}}
  \definecolor{fscolor}{rgb}{0.05,0.33,0.70}
  \definecolor{sscolor}{rgb}{0.78,0.22,0.10}
  % filters drawn as their frequency response: \highpass{x,y}{label}
  \newcommand\filterbox[3]{
    \draw[fill=white, line width=0.8pt] ([shift={(-3,-3)}]#1) rectangle ([shift={(3,3)}]#1);
    \draw[line width=0.8pt, line join=round, shift={(#1)}] #3;
    \node[above, inner sep=0.8mm] at ([shift={(0,3)}]#1) {#2};}
  \newcommand\highpass[2]{\filterbox{#1}{#2}{(-2,-1.7) -- (0,1.3) -- (2,1.3)}}
  \newcommand\lowpass[2]{\filterbox{#1}{#2}{(-2,1.3) -- (0,1.3) -- (2,-1.7)}}
  \tikzset{
    fs/.style={fscolor, line width=0.7pt},
    ss/.style={sscolor, line width=0.7pt},
    flow/.style={-{Latex[length=1.8mm, width=1.5mm]}},
    ref/.style={flow, dashed, line width=0.6pt},
    crossing/.style={preaction={draw, white, solid, -, line width=2.5pt}},
    wave/.style={flow, decorate, decoration={snake, amplitude=0.7mm, segment length=2.2mm, post length=1.8mm}},
    housing/.style={black!45, line width=0.5pt, rounded corners=1mm},
    cryostat/.style={line width=0.8pt, dash pattern=on 4pt off 1.5pt on 0.8pt off 1.5pt},
    electrode/.style={below=0.8mm, align=center, inner sep=0.3mm},
    mix/.style={draw, circle, line width=0.6pt, minimum size=6.5mm},
    lockin/.style={draw, line width=0.6pt, align=center, minimum height=8mm, inner xsep=1mm, inner ysep=0.5mm},
  }
""").draw()

s.close('all')
s.show()
s.write_pdf('double_membrane_circuit')