#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF 外包装资料文本 + 页面渲染提取。
用法: python extract_packaging_text.py <pdf路径> --out <输出目录>
输出:
  <out>/extracted.md   - 按页面/坐标组织的文本清单
  <out>/images/page_<n>.png - 每页渲染图（用于核对标识图形与尺寸）
依赖: pypdf, pymupdf(fitz)
说明: 只读原始文件，不修改；.ai 文件如为 PDF 兼容格式可直接传入；纯图片/扫描件请走人工读图路径。
"""
import argparse
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", help="PDF/AI 文件路径")
    ap.add_argument("--out", default="./extract_out", help="输出目录")
    ap.add_argument("--dpi", type=int, default=150, help="页面渲染分辨率")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    img_dir = os.path.join(args.out, "images")
    os.makedirs(img_dir, exist_ok=True)

    pages = []
    # 文本
    try:
        from pypdf import PdfReader
        reader = PdfReader(args.pdf)
        for i, page in enumerate(reader.pages, 1):
            try:
                txt = page.extract_text() or ""
            except Exception as e:
                txt = "[extract_text failed: %s]" % e
            pages.append((i, txt))
    except Exception as e:
        print("[warn] pypdf 文本提取失败: %s" % e)

    # 渲染
    rendered = 0
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz  # PyMuPDF（旧版）
        doc = fitz.open(args.pdf)
        for i in range(len(doc)):
            pix = doc[i].get_pixmap(dpi=args.dpi)
            p = os.path.join(img_dir, "page_%d.png" % (i + 1))
            pix.save(p)
            rendered += 1
        doc.close()
    except Exception as e:
        print("[warn] PyMuPDF 渲染失败: %s" % e)

    # 写 md
    md = ["# 外包装资料提取\n", "文件: %s\n" % args.pdf, "页数: %d | 渲染页: %d\n" % (len(pages), rendered)]
    for i, txt in pages:
        md.append("\n## 第 %d 页\n" % i)
        md.append("```\n%s\n```\n" % txt.strip())
    md_path = os.path.join(args.out, "extracted.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("".join(md))
    print("已生成: %s" % md_path)
    print("页面渲染: %s (共 %d 页)" % (img_dir, rendered))


if __name__ == "__main__":
    main()
