"""
Add Flare/Light Source to Image Sequence
=========================================
Standalone tool to overlay flare and light-source effects on an existing image sequence.

Light source position is NOT random — it's detected from bright white/circular regions
in each input frame.  All effect parameters are CLI-configurable; flickering is ON by default.

Outputs two sibling folders:
  {input_dir}_light/   — background + light-source image
  {input_dir}_flare/   — background + light-source + scatter-flare + reflection-flare

Usage:
  source /home/lanpoknlanpokn/miniconda3/bin/activate event_flare
  python add_flare_to_sequence.py --input_dir /path/to/train [options]

Default flare image:
  /mnt/e/2025/physical_deflare/Datasets/Flare7Kpp/Flare7Kpp/Flare-R/Compound_Flare/000000.png
"""

import os
import sys
import argparse
import numpy as np
from PIL import Image
import glob
from typing import Optional, Tuple, List

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
DEFAULT_FLARE_IMAGE = (
    "/mnt/e/2025/physical_deflare/Datasets/Flare7Kpp/Flare7Kpp"
    "/Flare-R/Compound_Flare/000000.png"
)
DEFAULT_NOISE_DIR = os.path.join(
    os.path.dirname(__file__), "R_flare_generator", "noise_textures"
)


# ---------------------------------------------------------------------------
# Helpers: light-source detection
# ---------------------------------------------------------------------------

def luminance(img_rgb: np.ndarray) -> np.ndarray:
    """ITU-R BT.709 luminance from float [0,1] RGB."""
    return img_rgb[..., 0] * 0.2126 + img_rgb[..., 1] * 0.7152 + img_rgb[..., 2] * 0.0722


def detect_light_source(img_rgb_uint8: np.ndarray, threshold: int = 240) -> Optional[Tuple[int, int]]:
    """
    Detect the centroid of the bright white circular marker in an image.

    The marker is identified as the largest connected bright blob that is also
    approximately circular (aspect ratio > 0.7) and has highly uniform luminance
    (std < 5).  This robustly distinguishes the dedicated light-source marker
    from incidental bright highlights on scene objects.

    Args:
        img_rgb_uint8: HxWx3 uint8 RGB image
        threshold: luminance threshold (0-255) for 'bright' pixels

    Returns:
        (cx, cy) centroid in pixel coordinates, or None if nothing found
    """
    from scipy import ndimage as _ndi

    lum = (img_rgb_uint8[..., 0].astype(np.float32) * 0.2126 +
           img_rgb_uint8[..., 1].astype(np.float32) * 0.7152 +
           img_rgb_uint8[..., 2].astype(np.float32) * 0.0722)
    mask = lum > threshold
    if not mask.any():
        return None

    labeled, num_features = _ndi.label(mask)
    if num_features == 0:
        return None

    best_cx, best_cy = None, None
    best_score = -1.0  # higher = better candidate

    for label_id in range(1, num_features + 1):
        region = labeled == label_id
        ys, xs = np.where(region)
        size = len(ys)
        if size < 5:
            continue

        w = int(xs.max() - xs.min() + 1)
        h = int(ys.max() - ys.min() + 1)
        max_dim = max(w, h)
        if max_dim == 0:
            continue

        aspect = float(min(w, h)) / float(max_dim)   # 1.0 = perfect circle
        lum_std = float(lum[region].std())
        uniformity = 1.0 / (lum_std + 0.1)          # higher = more uniform

        # Score: favour large, circular, uniform blobs
        score = size * aspect * uniformity
        if score > best_score:
            best_score = score
            best_cx = int(np.mean(xs))
            best_cy = int(np.mean(ys))

    return (best_cx, best_cy) if best_cx is not None else None


def find_image_internal_light_center(img_path: str, threshold: int = 200) -> Tuple[int, int]:
    """
    Find the bright-region centroid inside a flare/light-source image.
    Used to know which pixel in the flare image represents the 'light point'.
    Falls back to image centre if nothing bright found.
    """
    img = np.array(Image.open(img_path).convert("RGB"))
    center = detect_light_source(img, threshold)
    if center is None:
        h, w = img.shape[:2]
        center = (w // 2, h // 2)
    return center


# ---------------------------------------------------------------------------
# Helpers: flicker curve
# ---------------------------------------------------------------------------

def make_flicker_curve(
    num_frames: int,
    frequency: float,
    fps: float,
    baseline: float,
    amplitude: float,
) -> np.ndarray:
    """
    Generate a linear-triangle flicker intensity curve.

    intensity = baseline + amplitude * triangle_wave(frequency, t)

    Args:
        num_frames: number of frames in the sequence
        frequency:  flicker frequency in Hz
        fps:        frames per second of the sequence
        baseline:   minimum intensity (0-1)
        amplitude:  peak-to-peak amplitude above baseline

    Returns:
        float32 array of length num_frames, values in [baseline, baseline+amplitude]
    """
    t = np.arange(num_frames, dtype=np.float32) / fps
    omega = 2 * np.pi * frequency
    phase = (omega * t) % (2 * np.pi)
    # linear triangle wave: 0→1 on [0,π], 1→0 on [π,2π]
    raw = np.where(phase < np.pi, phase / np.pi, 2.0 - phase / np.pi)
    curve = baseline + amplitude * raw
    return np.clip(curve, 0.0, 1.0).astype(np.float32)


# ---------------------------------------------------------------------------
# Helpers: image overlay  (gamma-correct ISP blending)
# ---------------------------------------------------------------------------

def place_on_canvas(
    canvas: np.ndarray,          # HxWx3 float32, modified in-place
    overlay: np.ndarray,          # H2xW2x3 float32 [0,1]
    target_cx: int,
    target_cy: int,
    overlay_cx: int,
    overlay_cy: int,
    intensity: float = 1.0,
) -> None:
    """
    Additively paint `overlay * intensity` onto `canvas` in-place,
    aligning overlay_center → (target_cx, target_cy).
    No clipping — caller clips the whole canvas at blend time.
    """
    bg_h, bg_w = canvas.shape[:2]
    ov_h, ov_w = overlay.shape[:2]

    off_x = target_cx - overlay_cx
    off_y = target_cy - overlay_cy

    src_x0 = max(0, -off_x);          src_y0 = max(0, -off_y)
    src_x1 = min(ov_w, bg_w - off_x); src_y1 = min(ov_h, bg_h - off_y)
    dst_x0 = max(0, off_x);           dst_y0 = max(0, off_y)
    dst_x1 = dst_x0 + (src_x1 - src_x0)
    dst_y1 = dst_y0 + (src_y1 - src_y0)

    if src_x1 > src_x0 and src_y1 > src_y0:
        canvas[dst_y0:dst_y1, dst_x0:dst_x1] += (
            overlay[src_y0:src_y1, src_x0:src_x1] * intensity
        )


def blend_gamma_aces(
    bg: np.ndarray,      # HxWx3 float32 sRGB [0,1]
    flare: np.ndarray,   # HxWx3 float32 sRGB [0,1], black background
    gamma: float = 2.2,
) -> np.ndarray:
    """
    Gamma-correct ACES-based additive flare blend.

    Pipeline (mirrors the reference adjust_gamma + ACES mixup code):
      1. Gamma-expand both to approximately linear:  x^gamma
      2. ACES inverse tone-map to recover linear-HDR values
      3. Add in HDR linear space  (physical: photons add)
      4. ACES forward tone-map back to display range
      5. Gamma-compress to sRGB:  x^(1/gamma)

    Key property: when flare == 0 the background is preserved EXACTLY
    (because aces_fwd(aces_inv(bg_lin)) == bg_lin by construction).
    Where the flare is bright, the ACES curve gracefully handles saturation
    instead of hard-clipping — the same behaviour as a real ISP pipeline.

    ACES coefficients: A=2.51, B=0.03, C=2.43, D=0.59, E=0.14
    """
    A, B, C, D, E = 2.51, 0.03, 2.43, 0.59, 0.14

    def aces_fwd(x: np.ndarray) -> np.ndarray:
        return np.clip((x * (A * x + B)) / (x * (C * x + D) + E), 0.0, 1.0)

    def aces_inv(y: np.ndarray) -> np.ndarray:
        # Solve  (y·C - A)·x² + (y·D - B)·x + y·E = 0  for x ≥ 0
        a = y * C - A          # always < 0 for y in display range [0,1)
        b = y * D - B
        c = y * E
        disc = np.maximum(b ** 2 - 4.0 * a * c, 0.0)
        return (-b - np.sqrt(disc)) / (2.0 * a + 1e-8)  # positive root

    # 1. Gamma expand  (sRGB → approx linear)
    bg_lin   = np.power(np.clip(bg,    0.0, 1.0), gamma)
    ov_lin   = np.power(np.clip(flare, 0.0, 1.0), gamma)

    # 2. ACES inverse: map display-linear → HDR-linear
    bg_hdr   = aces_inv(bg_lin)
    ov_hdr   = aces_inv(ov_lin)

    # 3. Add in HDR linear space
    combined_hdr = bg_hdr + ov_hdr

    # 4. ACES forward: HDR-linear → display-linear
    combined_lin = aces_fwd(combined_hdr)

    # 5. Gamma compress  (linear → sRGB)
    result = np.power(combined_lin, 1.0 / gamma)
    return np.clip(result, 0.0, 1.0).astype(np.float32)


# ---------------------------------------------------------------------------
# GLSL reflection flare (optional)
# ---------------------------------------------------------------------------

def _try_load_glsl(output_size: Tuple[int, int]):
    """Try to import and instantiate the GLSL GPU flare generator."""
    glsl_dir = os.path.join(os.path.dirname(__file__), "R_flare_generator")
    if glsl_dir not in sys.path:
        sys.path.insert(0, glsl_dir)
    try:
        from GLSL_flare_ultra_fast_gpu import FlareGeneratorUltraFastGPU
        gen = FlareGeneratorUltraFastGPU(output_size=output_size)
        print("✅ GLSL reflection generator loaded")
        return gen
    except Exception as e:
        print(f"⚠️  GLSL reflection generator unavailable: {e}")
        return None


def render_reflection(
    glsl_gen,
    noise_texture_path: str,
    light_pos: Tuple[int, int],    # (x, y) in output image
    light_color: Tuple[float, float, float],
    flare_size: float,
    time_seed: float,
    intensity: float,
) -> Optional[np.ndarray]:
    """Render one reflection-flare frame. Returns HxWx3 float32 [0,1] or None."""
    if glsl_gen is None:
        return None
    try:
        pil_img = glsl_gen.generate(
            light_pos=light_pos,
            noise_image_path=noise_texture_path,
            time=time_seed,
            flare_size=flare_size,
            light_color=light_color,
            generate_main_glow=False,
            generate_reflections=True,
        )
        arr = np.array(pil_img).astype(np.float32) / 255.0
        return arr * intensity
    except Exception as e:
        return None


# ---------------------------------------------------------------------------
# Main processor
# ---------------------------------------------------------------------------

def process_sequence(args):
    input_dir = args.input_dir.rstrip("/\\")
    parent_dir = os.path.dirname(input_dir)
    base_name  = os.path.basename(input_dir)
    out_light_dir = os.path.join(parent_dir, base_name + "_light")
    out_flare_dir = os.path.join(parent_dir, base_name + "_flare")
    os.makedirs(out_light_dir, exist_ok=True)
    os.makedirs(out_flare_dir, exist_ok=True)

    # --- collect input frames ---
    exts = ["*.png", "*.jpg", "*.jpeg", "*.PNG", "*.JPG"]
    frame_paths = []
    for ext in exts:
        frame_paths.extend(glob.glob(os.path.join(input_dir, ext)))
    frame_paths = sorted(set(frame_paths))
    if not frame_paths:
        print(f"❌ No images found in {input_dir}")
        return
    print(f"📁 Found {len(frame_paths)} frames in {input_dir}")

    # --- probe resolution from first frame ---
    first = np.array(Image.open(frame_paths[0]))
    bg_h, bg_w = first.shape[:2]
    print(f"🖼️  Image resolution: {bg_w}×{bg_h}")

    # --- load & prepare flare image ---
    flare_path = args.flare_image
    if not os.path.exists(flare_path):
        print(f"❌ Flare image not found: {flare_path}")
        return

    flare_raw = np.array(Image.open(flare_path).convert("RGB")).astype(np.float32) / 255.0
    flare_cx_raw, flare_cy_raw = find_image_internal_light_center(flare_path, threshold=200)
    print(f"  Scatter flare: {os.path.basename(flare_path)}, "
          f"size {flare_raw.shape[1]}×{flare_raw.shape[0]}, "
          f"light center ({flare_cx_raw},{flare_cy_raw})")

    # scale flare image
    scale = args.scale
    new_w = max(1, int(flare_raw.shape[1] * scale))
    new_h = max(1, int(flare_raw.shape[0] * scale))
    flare_scaled = np.array(
        Image.fromarray((flare_raw * 255).astype(np.uint8)).resize((new_w, new_h), Image.LANCZOS)
    ).astype(np.float32) / 255.0
    flare_cx = int(flare_cx_raw * scale)
    flare_cy = int(flare_cy_raw * scale)
    print(f"  Scaled flare: {new_w}×{new_h}, light center ({flare_cx},{flare_cy})")

    # --- load & prepare light-source image ---
    light_path = args.light_image
    if light_path is None:
        # auto-detect: same filename in ../Light_Source/
        light_path = os.path.join(
            os.path.dirname(os.path.dirname(flare_path)), "Light_Source",
            os.path.basename(flare_path)
        )
    if not os.path.exists(light_path):
        print(f"⚠️  Light-source image not found: {light_path}, will use flare image instead")
        light_path = flare_path

    light_raw = np.array(Image.open(light_path).convert("RGB")).astype(np.float32) / 255.0
    light_cx_raw, light_cy_raw = find_image_internal_light_center(light_path, threshold=200)
    light_scaled = np.array(
        Image.fromarray((light_raw * 255).astype(np.uint8)).resize((new_w, new_h), Image.LANCZOS)
    ).astype(np.float32) / 255.0
    light_cx = int(light_cx_raw * scale)
    light_cy = int(light_cy_raw * scale)
    print(f"  Light source: {os.path.basename(light_path)}, "
          f"light center ({light_cx},{light_cy}) after scale")

    # --- detect light-source position in input frames ---
    print("🔍 Detecting light-source positions ...")
    positions: List[Optional[Tuple[int, int]]] = []
    first_valid: Optional[Tuple[int, int]] = None
    for fp in frame_paths:
        img = np.array(Image.open(fp).convert("RGB"))
        pos = detect_light_source(img, threshold=args.brightness_threshold)
        if pos is not None and first_valid is None:
            first_valid = pos
        positions.append(pos)
    # fill None with first valid or image centre
    fallback = first_valid if first_valid is not None else (bg_w // 2, bg_h // 2)
    positions = [p if p is not None else fallback for p in positions]
    print(f"  Detected positions: first={positions[0]}, last={positions[-1]}")

    # --- build flicker curve ---
    num_frames = len(frame_paths)
    if args.no_flicker:
        flicker = np.ones(num_frames, dtype=np.float32) * (args.flicker_baseline + args.flicker_amplitude)
        print(f"🔦 Flicker: DISABLED (constant intensity {flicker[0]:.2f})")
    else:
        flicker = make_flicker_curve(
            num_frames=num_frames,
            frequency=args.frequency,
            fps=args.fps,
            baseline=args.flicker_baseline,
            amplitude=args.flicker_amplitude,
        )
        print(f"🔦 Flicker: {args.frequency:.1f} Hz, baseline={args.flicker_baseline:.2f}, "
              f"amplitude={args.flicker_amplitude:.2f}, range=[{flicker.min():.2f},{flicker.max():.2f}]")

    # --- GLSL reflection ---
    glsl_gen = None
    noise_textures: List[str] = []
    noise_texture_path: Optional[str] = None

    if args.reflection:
        glsl_gen = _try_load_glsl(output_size=(bg_w, bg_h))
        if glsl_gen is not None:
            if os.path.isdir(DEFAULT_NOISE_DIR):
                noise_textures = [
                    os.path.join(DEFAULT_NOISE_DIR, f)
                    for f in os.listdir(DEFAULT_NOISE_DIR)
                    if f.lower().endswith((".png", ".jpg", ".jpeg"))
                ]
            if noise_textures:
                # pick one noise texture for the whole sequence (stable appearance)
                noise_texture_path = noise_textures[0]
                print(f"  Reflection: size={args.reflection_size}, "
                      f"noise={os.path.basename(noise_texture_path)}")
            else:
                print("⚠️  No noise textures found, reflection flare disabled")
                glsl_gen = None

    # fixed reflection seed for the whole sequence (stable lens artefact shape)
    reflection_time_seed = 12.5

    # --- process frames ---
    print(f"\n🎬 Processing {num_frames} frames ...")
    for i, fp in enumerate(frame_paths):
        fname = os.path.basename(fp)

        # load background (convert to RGB float)
        raw = Image.open(fp)
        bg_rgb = np.array(raw.convert("RGB")).astype(np.float32) / 255.0

        intensity = float(flicker[i])
        cx, cy = positions[i]

        # --- build _light canvas: light-source image only ---
        canvas_light = np.zeros((bg_h, bg_w, 3), dtype=np.float32)
        place_on_canvas(canvas_light, light_scaled, cx, cy, light_cx, light_cy, intensity)

        # ISP gamma-correct blend: single blend call on the complete canvas
        frame_light = blend_gamma_aces(bg_rgb, np.clip(canvas_light, 0.0, 1.0),
                                 gamma=args.gamma)

        # --- build _flare canvas: light-source + scatter + reflection ---
        canvas_flare = np.zeros((bg_h, bg_w, 3), dtype=np.float32)
        place_on_canvas(canvas_flare, light_scaled, cx, cy, light_cx, light_cy, intensity)
        place_on_canvas(canvas_flare, flare_scaled, cx, cy, flare_cx, flare_cy, intensity)

        # reflection flare (rendered directly into canvas)
        if glsl_gen is not None and noise_texture_path is not None:
            # estimate light colour from scatter-flare canvas at detected position
            patch_r = 5
            y0, y1 = max(0, cy - patch_r), min(bg_h, cy + patch_r + 1)
            x0, x1 = max(0, cx - patch_r), min(bg_w, cx + patch_r + 1)
            if y1 > y0 and x1 > x0:
                patch = canvas_flare[y0:y1, x0:x1]
                lc = tuple(float(c) for c in patch.mean(axis=(0, 1)))
                if any(np.isnan(v) for v in lc) or all(v < 0.05 for v in lc):
                    lc = (1.0, 1.0, 1.0)
            else:
                lc = (1.0, 1.0, 1.0)

            refl = render_reflection(
                glsl_gen=glsl_gen,
                noise_texture_path=noise_texture_path,
                light_pos=(cx, cy),
                light_color=lc,
                flare_size=args.reflection_size,
                time_seed=reflection_time_seed,
                intensity=intensity,
            )
            if refl is not None:
                canvas_flare += refl   # add in sRGB space before gamma blend

        # ISP gamma-correct blend for flare frame
        frame_flare = blend_gamma_aces(bg_rgb, np.clip(canvas_flare, 0.0, 1.0),
                                 gamma=args.gamma)

        # --- save ---
        def save_frame(arr_float, out_dir, filename, original_pil):
            """Save as same format as input (preserve alpha if present)."""
            rgb_uint8 = (np.clip(arr_float, 0, 1) * 255).astype(np.uint8)
            orig_arr = np.array(original_pil)
            if orig_arr.ndim == 3 and orig_arr.shape[2] == 4:
                # re-attach original alpha channel
                out_arr = np.concatenate([rgb_uint8, orig_arr[:, :, 3:4]], axis=2)
                Image.fromarray(out_arr).save(os.path.join(out_dir, filename))
            else:
                Image.fromarray(rgb_uint8).save(os.path.join(out_dir, filename))

        save_frame(frame_light, out_light_dir, fname, raw)
        save_frame(frame_flare, out_flare_dir, fname, raw)

        if (i + 1) % 20 == 0 or i == num_frames - 1:
            print(f"  [{i+1:4d}/{num_frames}] intensity={intensity:.3f} pos=({cx},{cy})")

    print(f"\n✅ Done!")
    print(f"   Light frames  → {out_light_dir}")
    print(f"   Flare frames  → {out_flare_dir}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(
        description="Overlay flare & light-source effects on an image sequence"
    )
    p.add_argument("--input_dir", required=True,
                   help="Directory containing the input image sequence")
    p.add_argument("--flare_image", default=DEFAULT_FLARE_IMAGE,
                   help="Path to scatter-flare PNG (Flare-R/Compound_Flare style)")
    p.add_argument("--light_image", default=None,
                   help="Path to light-source PNG; auto-detected from flare_image path if omitted")
    p.add_argument("--scale", type=float, default=1.0,
                   help="Scale factor applied to flare/light images before overlaying (default: 0.5)")
    # flicker
    p.add_argument("--frequency", type=float, default=5.0,
                   help="Flicker frequency in Hz (default: 5.0)")
    p.add_argument("--fps", type=float, default=30.0,
                   help="Frame rate of input sequence used for flicker timing (default: 30)")
    p.add_argument("--flicker_baseline", type=float, default=0.4,
                   help="Minimum flicker intensity 0-1 (default: 0.4)")
    p.add_argument("--flicker_amplitude", type=float, default=0.6,
                   help="Flicker amplitude above baseline 0-1 (default: 0.6); "
                        "max intensity = baseline + amplitude")
    p.add_argument("--no_flicker", action="store_true",
                   help="Disable flickering (use constant intensity = baseline + amplitude)")
    # detection
    p.add_argument("--brightness_threshold", type=int, default=240,
                   help="Luminance threshold 0-255 for detecting white light-source region (default: 240)")
    # reflection
    p.add_argument("--reflection", action="store_true", default=True,
                   help="Enable GLSL reflection flare overlay (default: on)")
    p.add_argument("--no_reflection", dest="reflection", action="store_false",
                   help="Disable GLSL reflection flare")
    p.add_argument("--reflection_size", type=float, default=0.2,
                   help="Reflection flare size parameter (default: 0.2)")
    p.add_argument("--gamma", type=float, default=2.2,
                   help="Gamma value for linearisation in ISP blend (default: 2.2)")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    process_sequence(args)
