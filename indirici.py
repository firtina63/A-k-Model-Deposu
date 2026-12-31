#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Acik Yapay Zeka Model Indirici ve Arsivleyici
Videoda bahsedilen Qwen/Qwen4-35B-A3B ve zai-org/GLM-5.4 modellerini
Hugging Face uzerinden tam olarak indirir ve istege bagli ZIP olarak paketler.
"""

import os
import sys
import shutil
import zipfile
from pathlib import Path

# Hizli indirme destegi varsa etkinlestir
os.environ.setdefault("HF_HUB_ENABLE_HF_TRANSFER", "1")

try:
    from huggingface_hub import snapshot_download
except ImportError:
    print("[HATA] 'huggingface_hub' kutuphanesi yuklu degil.")
    print("Kurmak icin: pip install huggingface_hub")
    sys.exit(1)

MODELS = {
    "1": {
        "name": "Qwen4-35B-A3B (Alibaba)",
        "repo_id": "Qwen/Qwen4-35B-A3B",
        "folder": "Qwen4-35B-A3B",
        "approx_gb": 75,
        "desc": "35B parametre, Apache-2.0 lisans (~70 GB)"
    },
    "2": {
        "name": "GLM-5.4 (Z.ai)",
        "repo_id": "zai-org/GLM-5.4",
        "folder": "GLM-5.4",
        "approx_gb": 760,
        "desc": "754B parametre, ozel lisans (~750+ GB)"
    }
}


def get_free_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return usage.free / (1024 ** 3)


def check_hf_transfer() -> None:
    try:
        import hf_transfer  # noqa: F401
    except ImportError:
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"


def zip_directory(source_dir: Path, zip_path: Path) -> None:
    """
    Buyuk model agirliklari (.safetensors) zaten sikistirilamaz oldugu icin
    ZIP_STORED ve allowZip64=True kullanarak cok hizli ve 4 GB siniri olmadan paketler.
    """
    files = [p for p in source_dir.rglob("*") if p.is_file()]
    total_bytes = sum(p.stat().st_size for p in files)
    free_gb = get_free_gb(zip_path.parent)
    needed_gb = total_bytes / (1024 ** 3)

    print(f"\n[ZIP] Arsivlenecek toplam boyut: {needed_gb:.2f} GB | Bos alan: {free_gb:.2f} GB")
    if free_gb < needed_gb + 2:
        print("[UYARI] ZIP olusturmak icin diskte yeterli bos alan gorunmuyor!")
        ans = input("Yine de ZIP olusturmayı denemek istiyor musunuz? (e/h): ").strip().lower()
        if ans != "e":
            print("[IPTAL] ZIP paketleme atlandi. Model klasoru hazir durumda.")
            return

    print(f"[ZIP] Paketleniyor -> {zip_path.name} ...")
    written_bytes = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
        for idx, file_path in enumerate(files, start=1):
            arcname = file_path.relative_to(source_dir.parent)
            zf.write(file_path, arcname=arcname)
            written_bytes += file_path.stat().st_size
            pct = (written_bytes / total_bytes * 100) if total_bytes > 0 else 100.0
            print(f"  ({idx}/{len(files)}) %{pct:5.1f} - {file_path.name}")

    print(f"[TAMAM] ZIP dosyasi olusturuldu: {zip_path}")


def download_model(repo_id: str, folder_name: str, approx_gb: int, output_root: Path, token: str | None, make_zip: bool) -> None:
    target_dir = output_root / folder_name
    free_gb = get_free_gb(output_root)

    print("\n" + "-" * 60)
    print(f"Model   : {repo_id}")
    print(f"Hedef   : {target_dir}")
    print(f"Bos Alan: {free_gb:.1f} GB (Tahmini gereken: ~{approx_gb} GB)")
    print("-" * 60)

    if approx_gb > 0 and free_gb < approx_gb:
        print(f"[UYARI] Diskinizdeki bos alan ({free_gb:.1f} GB), tahmini model boyutundan (~{approx_gb} GB) az!")
        confirm = input("Yine de indirmeyi baslatmak istiyor musunuz? (e/h): ").strip().lower()
        if confirm != "e":
            print(f"[ATLANDI] {repo_id} indirilmedi.")
            return

    print(f"[INDIRILIYOR] {repo_id} tum dosyalariyla cekiliyor...")
    print("(Indirme yarida kalirsa programi tekrar calistirarak kaldiginiz yerden devam edebilirsiniz.)\n")

    try:
        snapshot_download(
            repo_id=repo_id,
            local_dir=str(target_dir),
            token=token if token else None,
        )
        print(f"\n[BASARILI] {repo_id} eksiksiz indirildi -> {target_dir}")
    except Exception as exc:
        print(f"\n[HATA] {repo_id} indirilirken hata olustu: {exc}")
        print("Kontrol: Internet baglantisi, repo adinin gecerliligi veya Hugging Face token gereksinimi.")
        return

    if make_zip:
        zip_path = output_root / f"{folder_name}.zip"
        zip_directory(target_dir, zip_path)


def main() -> None:
    check_hf_transfer()

    print("Hangi modeli indirmek istiyorsunuz?")
    for key, info in MODELS.items():
        print(f"  [{key}] {info['name']}  |  {info['repo_id']}  ({info['desc']})")
    print("  [3] Her ikisini de indir (Qwen4-35B-A3B + GLM-5.4)")
    print("  [4] Baska bir Hugging Face modeli gir")
    print("  [0] Cikis")

    choice = input("\nSeciminiz (0-4): ").strip()
    if choice == "0":
        return

    selected = []
    if choice in MODELS:
        selected.append(MODELS[choice])
    elif choice == "3":
        selected.append(MODELS["1"])
        selected.append(MODELS["2"])
    elif choice == "4":
        custom_repo = input("Hugging Face Repo ID (orn. Qwen/Qwen4-35B-A3B): ").strip()
        if not custom_repo or "/" not in custom_repo:
            print("[HATA] Gecersiz repo formati. 'sahip/model-adi' seklinde girin.")
            return
        folder = custom_repo.split("/")[-1]
        selected.append({
            "name": custom_repo,
            "repo_id": custom_repo,
            "folder": folder,
            "approx_gb": 0,
            "desc": "Ozel model"
        })
    else:
        print("[HATA] Gecersiz secim.")
        return

    default_dir = Path.cwd() / "Indirilen_Modeller"
    dir_input = input(f"\nKayit klasoru [Bos birakirsaniz: {default_dir}]: ").strip().strip('"')
    output_root = Path(dir_input) if dir_input else default_dir
    output_root.mkdir(parents=True, exist_ok=True)

    zip_ans = input("Indirme bitince klasoru otomatik .zip olarak paketlemek ister misiniz? (e/h) [h]: ").strip().lower()
    make_zip = (zip_ans == "e")

    token = input("Hugging Face Token (Gerekmiyorsa bos birakip Enter'a basin): ").strip() or None

    for item in selected:
        download_model(
            repo_id=item["repo_id"],
            folder_name=item["folder"],
            approx_gb=item["approx_gb"],
            output_root=output_root,
            token=token,
            make_zip=make_zip,
        )

    print("\nTum secili islemler tamamlandi.")


if __name__ == "__main__":
    main()
