# Startfoto mit Real-ESRGAN schärfer hochrechnen: python foto.py ein.png aus.png breite hoehe
import sys, urllib.request, numpy as np, cv2
ein, aus, B, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); b = cv2.imread(ein)
try:
    import torch, spandrel
    urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth", "x2.pth")
    m = spandrel.ModelLoader().load_from_file("x2.pth").eval()
    t = torch.from_numpy(b[:, :, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
    with torch.inference_mode(): t = m(t)
    b = (t[0].clamp(0, 1).permute(1, 2, 0).numpy()[:, :, ::-1] * 255).round().astype(np.uint8); print("Foto hochgerechnet", b.shape)
except Exception as x: print("ohne Hochrechnen:", x)
cv2.imwrite(aus, cv2.resize(b, (B, H), interpolation=cv2.INTER_AREA if b.shape[1] >= B else cv2.INTER_LANCZOS4))
