import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stadt2 import *
out = sys.argv[1]; s = int(sys.argv[2]); sc_ = int(sys.argv[3]); which = sys.argv[4]
sc = reset()
if which == "a":   # Eli dribbelt auf dem Platz: "Huss, huss, huss"
    platz(); himmel2(sc)
    figur("eli", (-0.8, 0.4, 0), "worried", yaw=15, arm_r=(-35, 0, 0), arm_l=(10, 0, 0), leg_l=(15, 0, 0), leg_r=(-10, 0, 0))
    ball(-0.05, -0.15, 0.55)
    kamera(sc, (-2.6, -6.6, 1.6), (-0.4, 0.4, 1.6), lens=34, fokus=6.6, blende=2.2)
else:              # Straße, Eli + Bo laufen, Stadt im Hintergrund
    stadt2(); himmel2(sc)
    figur("eli", (-1.0, -0.4, 0), "grin", yaw=-15, arm_l=(25, 0, 0), arm_r=(-25, 0, 0), leg_l=(-20, 0, 0), leg_r=(20, 0, 0))
    figur("bo", (1.0, 0.2, 0), "smile", yaw=10, arm_l=(-20, 0, 0), arm_r=(20, 0, 0), leg_l=(18, 0, 0), leg_r=(-18, 0, 0))
    kamera(sc, (0.4, -9.5, 2.2), (0.0, 1.5, 2.6), lens=30, fokus=9.5, blende=3.5)
sc.cycles.use_adaptive_sampling = True
t = time.time(); render(sc, out, s, sc_); print("ZEIT", round(time.time() - t, 1))
