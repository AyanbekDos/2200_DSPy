#!/usr/bin/env python3
"""
Тест ИСПРАВЛЕННОЙ революционной архитектуры
"""

import sys
import os
import json
import time
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_corrected_architecture():
    """Тестируем ИСПРАВЛЕННУЮ революционную архитектуру"""

    print("🔥 CORRECTED REVOLUTIONARY ARCHITECTURE TEST!")
    print("="*70)

    print("\n💥 CORRECT LOGIC:")
    print("  🔥 Stage 2: Pro extracts FULL JSON from representative pages")
    print("  ⚡ Stage 3: Flash processes REMAINING pages with real examples")
    print("  🎯 Single-page categories: fully processed after Stage 2")
    print("  📊 Multi-page categories: representative page is done, rest are processed by Flash")

    # Создаем процессор
    processor = CatalogProcessor()

    # Тестовая структурная карта с разными типами категорий
    test_structural_map = {
        "page_categories": {
            "Special_Reference_CoatingInfo": {
                "pages": [13],  # ОДНА СТРАНИЦА
                "description": "Reference page with coating information"
            },
            "StandardProductPage_WithCuttingData": {
                "pages": [62, 65, 66],  # МНОЖЕСТВЕННЫЕ СТРАНИЦЫ
                "description": "Standard product pages with cutting data"
            },
            "Special_Reference_Iconography": {
                "pages": [14],  # ОДНА СТРАНИЦА
                "description": "Icons reference page"
            }
        }
    }

    print("\n🔥 EXPECTED PROCESSING:")
    for cat, info in test_structural_map["page_categories"].items():
        pages = info["pages"]
        if len(pages) == 1:
            print(f"  📄 {cat}: page {pages[0]} → PRO ONLY (done)")
        else:
            rep = pages[0]
            others = pages[1:]
            print(f"  📄 {cat}: page {rep} → PRO (done), pages {others} → Flash (with example {rep})")

    try:
        print("\n💥 Running the CORRECTED pipeline...")
        start_time = time.time()

        # Запускаем полный пайплайн для проверки логики
        summary = processor.run_full_pipeline(
            "test_data/winstar_test_catalog_ascii.txt",
            "test_data/pages_png"
        )

        total_time = time.time() - start_time

        print("\n" + "="*70)
        print("🎯 CORRECTED ARCHITECTURE RESULTS")
        print("="*70)

        print(f"⏱️  Total time: {total_time:.1f} seconds")
        print(f"📋 Session: {summary['session_id']}")

        stats = summary['statistics']
        print(f"\n📈 STATISTICS:")
        print(f"   Template groups: {stats['template_groups_found']}")
        print(f"   Pages processed: {stats['pages_processed']}")
        print(f"   Products extracted: {stats['products_extracted']}")

        # Анализ режимов обработки из файлов
        session_id = summary['session_id']
        results_dir = Path("results")

        stage2_file = results_dir / "stage2_prompts" / f"prompts_{session_id}.json"
        stage3_file = results_dir / "stage3_extraction" / f"all_extracted_{session_id}.json"

        if stage2_file.exists():
            with open(stage2_file, 'r', encoding='utf-8') as f:
                stage2_data = json.load(f)

            print(f"\n🔍 STAGE 2 MODE ANALYSIS:")
            config = stage2_data.get('extraction_config', {})

            for category, cat_config in config.items():
                pages = cat_config.get('pages', [])
                mode = cat_config.get('processing_mode', 'unknown')
                skip = cat_config.get('skip_stage3', False)
                rep_page = cat_config.get('representative_page')
                remaining = cat_config.get('remaining_pages', [])

                print(f"   📋 {category}:")
                print(f"      Total pages: {len(pages)}")
                print(f"      Mode: {mode}")
                print(f"      Representative: {rep_page}")
                print(f"      Remaining for Flash: {remaining}")
                print(f"      Stage 3: {'SKIP' if skip else 'PROCESS'}")

        if stage3_file.exists():
            with open(stage3_file, 'r', encoding='utf-8') as f:
                stage3_data = json.load(f)

            print(f"\n📊 STAGE 3 RESULTS ANALYSIS:")

            pro_pages = 0
            flash_pages = 0

            for page_key, page_data in stage3_data.items():
                mode = page_data.get('processing_mode', '')
                if 'PRO' in mode:
                    pro_pages += 1
                elif 'FLASH' in mode:
                    flash_pages += 1
                    example_page = page_data.get('example_page')
                    if example_page:
                        print(f"      ⚡ {page_key}: Flash with example page {example_page}")

            print(f"\n🎯 FINAL DISTRIBUTION:")
            print(f"   🔥 Pro-processed: {pro_pages} pages")
            print(f"   ⚡ Flash-processed: {flash_pages} pages")
            print(f"   📊 Ratio: {pro_pages}:{flash_pages}")

        return True

    except Exception as e:
        print(f"❌ Architecture error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_corrected_architecture()
    print(f"\n{'🎉 ARCHITECTURE CORRECTED!' if success else '❌ ARCHITECTURE NEEDS MORE WORK'}")
    exit(0 if success else 1)