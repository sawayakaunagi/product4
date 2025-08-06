#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re

def normalize_company_name(company_name: str) -> str:
    """Normalize company name for consistent duplicate checking"""
    if not company_name:
        return ""
    
    # Convert to lowercase and strip whitespace
    normalized = company_name.lower().strip()
    
    # Remove 【】brackets and contents (e.g., 【旧：...】)
    normalized = re.sub(r'【[^】]*】', '', normalized)
    
    # Remove [] brackets and contents
    normalized = re.sub(r'\[[^\]]*\]', '', normalized)
    
    # Remove () brackets and contents if they contain common indicators
    normalized = re.sub(r'\([^)]*(?:株式会社|有限会社|合同会社|合資会社|合名会社|プライム|スタンダード|グロース|東証|上場)[^)]*\)', '', normalized)
    
    # Convert full-width to half-width
    full_to_half = str.maketrans(
        'ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ０１２３４５６７８９（）',
        'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789()'
    )
    normalized = normalized.translate(full_to_half)
    
    # Remove extra spaces and special characters
    normalized = re.sub(r'\s+', '', normalized)
    
    # Remove company type indicators at the beginning AND end
    prefixes_suffixes = [
        '株式会社', '有限会社', '合同会社', '合資会社', '合名会社', 
        '(株)', '(有)', '㈱', '㈲', '(同)', '(資)', '(名)'
    ]
    
    # Remove prefixes (at the beginning)
    for prefix in prefixes_suffixes:
        if normalized.startswith(prefix.lower()):
            normalized = normalized[len(prefix):].strip()
            break
    
    # Remove suffixes (at the end)
    for suffix in prefixes_suffixes:
        if normalized.endswith(suffix.lower()):
            normalized = normalized[:-len(suffix)].strip()
            break
    
    # Remove any remaining parentheses
    normalized = re.sub(r'[()（）]', '', normalized)
    
    # Final cleanup: remove extra spaces
    normalized = re.sub(r'\s+', '', normalized)
    
    return normalized

def test_company_names():
    """Test normalization with various company name patterns"""
    test_cases = [
        "(株)コベルコE&M【旧：(株)神鋼エンジニアリング&メンテナンス】",
        "株式会社コベルコE&M",
        "コベルコE&M株式会社",
        "(株)コベルコE&M",
        "コベルコE&M(株)",
        "住友精密工業(株)",
        "住友精密工業株式会社",
        "(株)住友精密工業",
        "御国色素(株)",
        "御国色素株式会社"
    ]
    
    print("🔍 企業名正規化テスト")
    print("=" * 80)
    
    for company_name in test_cases:
        normalized = normalize_company_name(company_name)
        print(f"RAW  : {company_name}")
        print(f"NORM : {normalized}")
        print("-" * 40)

if __name__ == "__main__":
    test_company_names()
