import cv2, numpy as np, json, re, glob
src0 = open("work/orion.py").read(); exec(src0[:src0.index("c = cv2.VideoCapture")])
T0, T1, FPS = 5.94, 175.4, 30000/1001
raG = np.arange(70, 95, 0.1); deG = np.arange(-16, 2.01, 0.1); RR, DD = np.meshgrid(raG, deG); app = DD-refr(-DD)
ST = {n: (float(RA[HIP == h][0]), float(DEC[HIP == h][0])) for n, h in {"Rigel": 24436, "Saiph": 27366, "Alnitak": 26727, "Alnilam": 26311, "Mintaka": 25930, "Sirius": 32349, "Canopus": 30438}.items()}
