"""
Isik Kontrolcusu v3 - Supervisor Controller
============================================
Baslangicta:
  - ISIK_1 ve ISIK_2 PointLight dugumlerini ACIK yapar.
  - APP_ZONE_1 ve APP_ZONE_2 zeminlerini SARI renge ayarlar.

Mesaj gelince:
  "KAPAT_1" -> ISIK_1 sondurulur + APP_ZONE_1 zemini SIYAHA cevrilir.
  "KAPAT_2" -> ISIK_2 sondurulur + APP_ZONE_2 zemini SIYAHA cevrilir.
"""

from controller import Supervisor

TIME_STEP = 32

SARI_EMISSIVE = [0.6, 0.5, 0.0]
SARI_BASE     = [1.0, 0.9, 0.0]
SIYAH         = [0.0, 0.0, 0.0]
KOYU_GRI      = [0.05, 0.05, 0.05]

supervisor = Supervisor()

# ---------------------------------------------------------------
# Receiver
# ---------------------------------------------------------------
receiver = supervisor.getDevice("receiver")
if receiver is None:
    print("[HATA] 'receiver' cihazi bulunamadi!")
else:
    receiver.enable(TIME_STEP)
    print("[BASLATMA] Receiver etkinlestirildi (kanal -1, tum kanallar).")

# ---------------------------------------------------------------
# Dugum yukleyici yardimci
# ---------------------------------------------------------------
def get_node(def_adi):
    node = supervisor.getFromDef(def_adi)
    if node is None:
        print(f"[HATA] '{def_adi}' DEF sahnede bulunamadi!")
    return node

def get_field(node, field_adi, def_adi=""):
    if node is None:
        return None
    field = node.getField(field_adi)
    if field is None:
        print(f"[HATA] '{def_adi}' icinde '{field_adi}' alani bulunamadi!")
    return field

# ---------------------------------------------------------------
# Isik ve zemin dugumlerini yukle
# ---------------------------------------------------------------
# { mesaj: { "on": SFBool_field, "emissive": SFColor_field, "base": SFColor_field } }
BOLGE = {}

for isik_def, app_def, mesaj in [
    ("ISIK_1", "APP_ZONE_1", "KAPAT_1"),
    ("ISIK_2", "APP_ZONE_2", "KAPAT_2"),
]:
    isik_node = get_node(isik_def)
    app_node  = get_node(app_def)

    on_field       = get_field(isik_node, "on",           isik_def)
    emissive_field = get_field(app_node,  "emissiveColor", app_def)
    base_field     = get_field(app_node,  "baseColor",     app_def)

    # --- 1) Baslangicta isigi ac ---
    if on_field is not None:
        on_field.setSFBool(True)
        print(f"[BASLATMA] '{isik_def}' ACILDI.")

    # --- 2) Baslangicta zemini sariya ayarla ---
    if emissive_field is not None:
        emissive_field.setSFColor(SARI_EMISSIVE)
    if base_field is not None:
        base_field.setSFColor(SARI_BASE)
    if emissive_field is not None or base_field is not None:
        print(f"[BASLATMA] '{app_def}' zemini SARI yapildi.")

    BOLGE[mesaj] = {
        "isik_def": isik_def,
        "app_def":  app_def,
        "on":       on_field,
        "emissive": emissive_field,
        "base":     base_field,
    }

print("[BASLATMA] Isik Kontrolcusu v3 aktif, komutlar bekleniyor...\n")

# ---------------------------------------------------------------
# Ana dongu
# ---------------------------------------------------------------
while supervisor.step(TIME_STEP) != -1:
    while receiver is not None and receiver.getQueueLength() > 0:
        try:
            mesaj = receiver.getString()
        except Exception:
            mesaj = receiver.getData().decode("utf-8")
        receiver.nextPacket()

        print(f"[MESAJ ALINDI] '{mesaj}'")

        if mesaj not in BOLGE:
            print(f"[UYARI] Bilinmeyen komut: '{mesaj}'")
            continue

        b = BOLGE[mesaj]

        if b["on"] is not None and b["on"].getSFBool():
            # Isigi kapat
            b["on"].setSFBool(False)

            # Zemini siyaha cevir
            if b["emissive"] is not None:
                b["emissive"].setSFColor(SIYAH)
            if b["base"] is not None:
                b["base"].setSFColor(KOYU_GRI)

            print("\n" + "=" * 60)
            print(f"  '{mesaj}' komutu islendi.")
            print(f"  {b['isik_def']}  -> SÖNDÜRÜLDÜ (on=False)")
            print(f"  {b['app_def']}   -> SIYAHA CEVRILDI")
            print("=" * 60 + "\n")
        else:
            print(f"[BILGI] '{b['isik_def']}' zaten kapali, islem atlandi.")
