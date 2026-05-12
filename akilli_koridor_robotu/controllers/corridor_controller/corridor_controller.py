"""
Akilli Koridor Asistani Robotu - Controller v4
===============================================
Durum makinesi (state machine):
  NAVIGATE     -> Braitenberg engel kacinma ile hedefe ilerle.
  DIRECT_NEXT  -> Hareket alginlandi; hic sapmadan bir sonraki hedefe git.
  SETTLE       -> Hedefe varildi; 0.3 sn dur, kamera titresmesi yatissin.
  ANALYZE      -> SABİT kamera ile sahne izle; hareket varsa ANINDA cik.
                  (Spin kaldirildi: donen kamera absdiff'i surekli asarak false-positive uretir.)
  DONE         -> Tum zoneler islendi; dur.

Zone kurallari:
  - Zone 1 : y >= 0.95  |  ISIK_1  -> canli varlik VARSA isik ACIK kalir
  - Zone 2 : y >= 2.65  |  ISIK_2  -> bos ise KAPAT_2 gonderilir

Hareket algılama:
  - absdiff -> binary threshold -> degisen piksel orani
  - MOTION_RATIO_THRESHOLD = 0.003 (sabit kamera icin, %0.3)
  - MOTION_FRAMES_REQUIRED = 3     (3 ardisik frame gerekli)

Engel kaçınma:
  - Braitenberg "fear" modeli: ipsilateral inhibitory
  - Sag sensörler sag motoru frenler -> sola döner
  - Sol sensörler sol motoru frenler -> saga döner
  - Motor hizlari HICBIR ZAMAN 0'in altina inmez (ileri yön zorunlu)
"""

import numpy as np
import cv2
from controller import Robot

# ---------------------------------------------------------------
# SABITLER
# ---------------------------------------------------------------
TIME_STEP = 32
MAX_SPEED  = 6.28

CRUISE_SPEED         = 0.50 * MAX_SPEED
FORWARD_MIN_SPEED    = 0.12 * MAX_SPEED   # motorlarin mutlak alt siniri (geri vites yok)
DIRECT_FORWARD_SPEED = 0.62 * MAX_SPEED   # hareket algilandiktan sonra direkt ilerleme
SPIN_SPEED           = 0.28 * MAX_SPEED   # analiz sirasinda yerinde donme hizi

# Braitenberg normalize tabanı: bu değerin uzerindekiler tam engel sayılır
SENSOR_NORM_MAX = 300.0

# Isikli bolgeler
ZONES = [
    {"arrival_y": 0.95, "msg": "KAPAT_1", "name": "ISIK_1"},
    {"arrival_y": 2.65, "msg": "KAPAT_2", "name": "ISIK_2"},
]

# Yerlesme (settle) sabitleri
SETTLE_DURATION_MS = 300
SETTLE_STEPS       = max(1, SETTLE_DURATION_MS // TIME_STEP)  # ~9 adim

# Hareket algilama
# Kamera analiz sirasinda SABİT DURUR (spin yok).
# Dönen kamera absdiff'i sürekli patlatır (false-positive); sabit kamerada
# gerçek hareket eşiği aşar, boş oda aşmaz.
MOTION_PIXEL_THRESHOLD = 10      # absdiff binary esigi
MOTION_RATIO_THRESHOLD = 0.003   # degisen piksel orani (%0.3) - sabit kamera icin
MOTION_FRAMES_REQUIRED = 3       # 3 ardisik frame -> kararlı karar

# Kamera analizi
ANALYSIS_DURATION_MS = 5000
ANALYSIS_STEPS       = ANALYSIS_DURATION_MS // TIME_STEP   # ~156 adim
CAMERA_WARMUP_FRAMES = 5

# Durumlar
STATE_NAVIGATE    = "NAVIGATE"
STATE_DIRECT_NEXT = "DIRECT_NEXT"
STATE_SETTLE      = "SETTLE"
STATE_ANALYZE     = "ANALYZE"
STATE_DONE        = "DONE"

# ---------------------------------------------------------------
# ROBOT BASLATMA
# ---------------------------------------------------------------
robot = Robot()

distance_sensors = []
for i in range(8):
    s = robot.getDevice(f"ps{i}")
    s.enable(TIME_STEP)
    distance_sensors.append(s)

gps = robot.getDevice("gps")
gps.enable(TIME_STEP)

left_motor  = robot.getDevice("left wheel motor")
right_motor = robot.getDevice("right wheel motor")
left_motor.setPosition(float("inf"))
right_motor.setPosition(float("inf"))
left_motor.setVelocity(0.0)
right_motor.setVelocity(0.0)

camera  = robot.getDevice("camera")
emitter = robot.getDevice("emitter")

print("[BASLATMA] Akilli Koridor Asistani v4 aktif.")
print(f"[BASLATMA] Toplam isikli bolge: {len(ZONES)}")
print("[BASLATMA] Navigasyona baslaniyor...\n")

# ---------------------------------------------------------------
# DURUM DEGISKENLERI
# ---------------------------------------------------------------
state            = STATE_NAVIGATE
current_zone_idx = 0
step_count       = 0

# Yerlesme (settle)
settle_counter = 0

# Analiz
camera_active      = False
camera_warmup      = 0
prev_gray          = None
analysis_counter   = 0
motion_detected    = False
motion_frame_count = 0

# Ilerleme takibi
prev_pos_y          = None
no_progress_counter = 0

# ---------------------------------------------------------------
# YARDIMCI: Braitenberg engel kaçınma (ileri yön garantili)
# ---------------------------------------------------------------
def compute_braitenberg_speeds():
    """
    Braitenberg 'fear' (korku) modeli - ipsilateral inhibitory baglantilar.

    E-puck sensör dizilimi:
      ps0 = on-sag    ps1 = sag-on-capraz    ps2 = sag
      ps7 = on-sol    ps6 = sol-on-capraz    ps5 = sol

    Kural:
      Sag tehdit (ps0, ps1, ps2) -> sag motoru frenle  -> sola don
      Sol tehdit (ps5, ps6, ps7) -> sol motoru frenle  -> saga don
      Her iki taraf engelli       -> az engelli tarafa don
    Motor hizlari her zaman >= FORWARD_MIN_SPEED (geri vites yok).
    """
    sv = [s.getValue() for s in distance_sensors]

    def n(v):
        return min(v / SENSOR_NORM_MAX, 1.0)

    # ps0, ps1, ps2 -> sag tehdit
    # ps5, ps6, ps7 -> sol tehdit
    right_threat = max(n(sv[0]), n(sv[1]), n(sv[2]))
    left_threat  = max(n(sv[5]), n(sv[6]), n(sv[7]))

    # Temel hiz
    lv = CRUISE_SPEED
    rv = CRUISE_SPEED

    # Ipsilateral inhibition
    lv -= left_threat  * CRUISE_SPEED * 0.85
    rv -= right_threat * CRUISE_SPEED * 0.85

    # On engel: her iki on sensör de yuklu ise daha az engelli tarafa ekstra itme ver
    front_right = n(sv[0])
    front_left  = n(sv[7])
    if (front_right + front_left) > 0.4:
        if right_threat >= left_threat:
            lv += CRUISE_SPEED * 0.35   # sola don
        else:
            rv += CRUISE_SPEED * 0.35   # saga don

    # Alt sinir: geri vites kesinlikle yok
    lv = max(FORWARD_MIN_SPEED, min(MAX_SPEED, lv))
    rv = max(FORWARD_MIN_SPEED, min(MAX_SPEED, rv))
    return lv, rv


def reset_analysis_vars():
    """Analiz degiskenlerini sifirla."""
    global camera_active, camera_warmup, prev_gray
    global analysis_counter, motion_detected, motion_frame_count
    camera_active      = False
    camera_warmup      = 0
    prev_gray          = None
    analysis_counter   = 0
    motion_detected    = False
    motion_frame_count = 0


# ---------------------------------------------------------------
# ANA DONGU
# ---------------------------------------------------------------
while robot.step(TIME_STEP) != -1:
    step_count += 1
    pos   = gps.getValues()
    pos_y = pos[1]
    y_delta     = 0.0 if prev_pos_y is None else (pos_y - prev_pos_y)
    prev_pos_y  = pos_y

    # ==================================================================
    # DONE
    # ==================================================================
    if state == STATE_DONE:
        left_motor.setVelocity(0.0)
        right_motor.setVelocity(0.0)
        continue

    # ==================================================================
    # NAVIGATE  /  DIRECT_NEXT
    # ==================================================================
    if state in (STATE_NAVIGATE, STATE_DIRECT_NEXT):

        # Tüm zoneler islendi mi?
        if current_zone_idx >= len(ZONES):
            state = STATE_DONE
            left_motor.setVelocity(0.0)
            right_motor.setVelocity(0.0)
            print("\n" + "=" * 60)
            print("  TUM ISIKLI BOLGELER ISLENDI.")
            print("  Robot gorevini tamamladi.")
            print("=" * 60 + "\n")
            continue

        zone     = ZONES[current_zone_idx]
        target_y = zone["arrival_y"]

        # Hedefe ulasildimi? -> SETTLE moduna gec
        if pos_y >= target_y:
            left_motor.setVelocity(0.0)
            right_motor.setVelocity(0.0)
            state          = STATE_SETTLE
            settle_counter = 0
            print(f"\n[ZONE {current_zone_idx + 1}] '{zone['name']}' bolgesine ulasildi! "
                  f"Konum: ({pos[0]:.2f}, {pos_y:.2f})")
            print(f"[ZONE {current_zone_idx + 1}] Yerlesme bekleniyor "
                  f"({SETTLE_DURATION_MS} ms)...\n")
            continue

        # Ilerleme izle; duruyorsa kavis ver (hep ileri)
        if y_delta <= 0.0:
            no_progress_counter += 1
        else:
            no_progress_counter = 0

        if state == STATE_DIRECT_NEXT:
            # Hareket algilandi: hicbir sapmadan dogru ilerle
            lv, rv = DIRECT_FORWARD_SPEED, DIRECT_FORWARD_SPEED
        else:
            # Normal navigasyon: Braitenberg
            lv, rv = compute_braitenberg_speeds()

        # Uzun suredir Y'de ilerleme yok -> hafif kavis ver (yine ileri)
        if no_progress_counter > 15:
            lv, rv = 0.22 * MAX_SPEED, 0.60 * MAX_SPEED
        if no_progress_counter > 30:
            lv, rv = 0.60 * MAX_SPEED, 0.22 * MAX_SPEED
        if no_progress_counter > 45:
            no_progress_counter = 0   # sayaci sifirla, tekrar dene

        lv = max(FORWARD_MIN_SPEED, min(MAX_SPEED, lv))
        rv = max(FORWARD_MIN_SPEED, min(MAX_SPEED, rv))
        left_motor.setVelocity(lv)
        right_motor.setVelocity(rv)

        if step_count % 100 == 0:
            print(f"[NAVIGASYON] Adim: {step_count} | "
                  f"Konum: ({pos[0]:.2f}, {pos_y:.2f}) | "
                  f"Hedef y >= {target_y:.2f} | Zone: {zone['name']}")

    # ==================================================================
    # SETTLE  —  kamera titresmesinin yatismasi icin 0.3 sn dur
    # ==================================================================
    elif state == STATE_SETTLE:
        left_motor.setVelocity(0.0)
        right_motor.setVelocity(0.0)
        settle_counter += 1

        if settle_counter >= SETTLE_STEPS:
            # Yerlesme bitti -> analiz moduna gec
            reset_analysis_vars()
            state = STATE_ANALYZE
            zone  = ZONES[current_zone_idx]
            print(f"[ZONE {current_zone_idx + 1}] Yerlesme tamamlandi. "
                  f"Sabit kamera taramasi basliyor ({ANALYSIS_DURATION_MS // 1000} sn)...\n")

    # ==================================================================
    # ANALYZE  —  SABİT kamera ile sahne izleme
    # Spin KALDIRILDI: dönen kamera absdiff'i sürekli aşıyor (false-positive).
    # Sabit kamerada gerçek hareket (canlı varlık) tespit edilir; boş oda 0'a yakın kalır.
    # ==================================================================
    elif state == STATE_ANALYZE:
        zone = ZONES[current_zone_idx]

        # Motorlar tamamen durmuş halde; kamera sabittir.
        left_motor.setVelocity(0.0)
        right_motor.setVelocity(0.0)

        # Kamerayi ilk gircede etkinlestir
        if not camera_active:
            camera.enable(TIME_STEP)
            camera_active = True
            camera_warmup = 0

        # Baslangic artefaktlarini atla
        camera_warmup += 1
        if camera_warmup < CAMERA_WARMUP_FRAMES:
            continue

        try:
            img_array = camera.getImageArray()
        except Exception:
            img_array = None

        if img_array is not None:
            frame = np.array(img_array, dtype=np.uint8)
            frame = np.transpose(frame, (1, 0, 2))
            gray  = cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)

            if prev_gray is not None:
                diff = cv2.absdiff(gray, prev_gray)
                _, motion_mask = cv2.threshold(
                    diff, MOTION_PIXEL_THRESHOLD, 255, cv2.THRESH_BINARY
                )
                motion_ratio = float(np.count_nonzero(motion_mask)) / float(motion_mask.size)

                if motion_ratio > MOTION_RATIO_THRESHOLD:
                    motion_frame_count += 1
                    if motion_frame_count >= MOTION_FRAMES_REQUIRED:
                        motion_detected = True
                else:
                    motion_frame_count = 0

                if analysis_counter % 30 == 0:
                    elapsed   = (analysis_counter * TIME_STEP) / 1000.0
                    remaining = ANALYSIS_DURATION_MS / 1000.0 - elapsed
                    durum     = "*** HAREKET VAR ***" if motion_detected else "Tarama..."
                    print(f"[TARAMA {zone['name']}] "
                          f"{elapsed:.1f}s / {ANALYSIS_DURATION_MS // 1000}s | "
                          f"Oran: {motion_ratio:.4f} | {durum}")

                # ---- ANINDA CIKIS: hareket algilandi, isiga dokunma ----
                if motion_detected:
                    left_motor.setVelocity(0.0)
                    right_motor.setVelocity(0.0)
                    camera.disable()
                    camera_active = False
                    print("\n" + "=" * 60)
                    print(f"  [{zone['name']}] CANLI VARLIK ALGILANDI!")
                    print("  KAPAT mesaji GONDERILMIYOR -> isik ACIK bırakiliyor.")
                    print("  Tarama ANINDA durduruldu -> bir sonraki hedefe gecis.")
                    print("=" * 60 + "\n")
                    current_zone_idx   += 1
                    prev_gray           = None
                    no_progress_counter = 0
                    state = (STATE_DIRECT_NEXT
                             if current_zone_idx < len(ZONES)
                             else STATE_DONE)
                    continue

            prev_gray = gray

        analysis_counter += 1

        # ---- Sure doldu: hareket algilanamadi -> isigi kapat ----
        if analysis_counter >= ANALYSIS_STEPS:
            left_motor.setVelocity(0.0)
            right_motor.setVelocity(0.0)
            camera.disable()
            camera_active = False

            print("\n" + "=" * 60)
            print(f"  [{zone['name']}] Tarama tamamlandi - hareket algilanamadi.")
            print(f"  Bolge bos -> isik SÖNDÜRÜLÜYOR ('{zone['msg']}' gonderiliyor).")
            if emitter is not None:
                emitter.send(zone["msg"].encode("utf-8"))
            else:
                print("  [UYARI] Emitter bulunamadi!")
            print("=" * 60 + "\n")

            current_zone_idx   += 1
            no_progress_counter = 0
            prev_gray           = None
            state               = STATE_NAVIGATE
