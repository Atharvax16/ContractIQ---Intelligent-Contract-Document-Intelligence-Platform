"""Generate sample contract PDFs for testing ContractIQ.

This uses a tiny dependency-free PDF writer so it runs with a plain Python
install (no reportlab required). The output PDFs contain real, multi-paragraph
contract-style text — enough to exercise parsing, chunking and embedding.

    python scripts/generate_samples.py
"""
from __future__ import annotations

import os
import textwrap

PAGE_WIDTH = 612
PAGE_HEIGHT = 792
MARGIN = 72
LINE_HEIGHT = 14
BODY_SIZE = 11
TITLE_SIZE = 16
HEADING_SIZE = 12
CHARS_PER_LINE = 92
LINES_PER_PAGE = int((PAGE_HEIGHT - 2 * MARGIN) / LINE_HEIGHT)


def _escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _layout_lines(title: str, sections: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Flatten a document into typed (kind, text) lines ready for rendering."""
    lines: list[tuple[str, str]] = [("title", title), ("blank", "")]
    for heading, body in sections:
        lines.append(("heading", heading))
        for paragraph in body.strip().split("\n\n"):
            wrapped = textwrap.wrap(" ".join(paragraph.split()), width=CHARS_PER_LINE)
            for line in wrapped or [""]:
                lines.append(("body", line))
            lines.append(("blank", ""))
    return lines


def _content_stream(page_lines: list[tuple[str, str]]) -> bytes:
    parts = [
        "BT",
        f"/F1 {BODY_SIZE} Tf",
        f"{LINE_HEIGHT} TL",
        f"{MARGIN} {PAGE_HEIGHT - MARGIN} Td",
    ]
    for kind, text in page_lines:
        if kind == "title":
            parts.append(f"/F1 {TITLE_SIZE} Tf")
            parts.append(f"({_escape(text)}) Tj")
            parts.append(f"/F1 {BODY_SIZE} Tf")
            parts.append("T*")
        elif kind == "heading":
            parts.append(f"/F1 {HEADING_SIZE} Tf")
            parts.append(f"({_escape(text)}) Tj")
            parts.append(f"/F1 {BODY_SIZE} Tf")
            parts.append("T*")
        elif kind == "blank":
            parts.append("T*")
        else:
            parts.append(f"({_escape(text)}) Tj")
            parts.append("T*")
    parts.append("ET")
    return "\n".join(parts).encode("latin-1", errors="replace")


def write_pdf(path: str, title: str, sections: list[tuple[str, str]]) -> None:
    """Write a multi-page PDF to ``path``."""
    lines = _layout_lines(title, sections)
    page_chunks = [
        lines[i : i + LINES_PER_PAGE]
        for i in range(0, len(lines), LINES_PER_PAGE)
    ] or [[("body", "")]]

    num_pages = len(page_chunks)
    page_ids = [4 + 2 * i for i in range(num_pages)]
    content_ids = [5 + 2 * i for i in range(num_pages)]

    objects: dict[int, bytes] = {}
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[2] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {num_pages} >>".encode()
    )
    objects[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"

    for index, chunk in enumerate(page_chunks):
        page_id = page_ids[index]
        content_id = content_ids[index]
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
            f"/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode()
        stream = _content_stream(chunk)
        objects[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode()
            + stream
            + b"\nendstream"
        )

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: dict[int, int] = {}
    max_id = max(objects)
    for obj_id in range(1, max_id + 1):
        offsets[obj_id] = len(out)
        out += f"{obj_id} 0 obj\n".encode()
        out += objects[obj_id]
        out += b"\nendobj\n"

    xref_pos = len(out)
    out += f"xref\n0 {max_id + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for obj_id in range(1, max_id + 1):
        out += f"{offsets[obj_id]:010d} 00000 n \n".encode()
    out += b"trailer\n"
    out += f"<< /Size {max_id + 1} /Root 1 0 R >>\n".encode()
    out += f"startxref\n{xref_pos}\n%%EOF".encode()

    with open(path, "wb") as handle:
        handle.write(out)


SAMPLE_CONTRACTS: list[tuple[str, str, list[tuple[str, str]]]] = [
    (
        "master_services_agreement.pdf",
        "MASTER SERVICES AGREEMENT",
        [
            (
                "1. Parties and Effective Date",
                "This Master Services Agreement (the \"Agreement\") is entered into "
                "as of January 15, 2026 (the \"Effective Date\") by and between "
                "Northwind Analytics Inc., a Delaware corporation with offices at "
                "500 Market Street, San Francisco, California (the \"Provider\"), "
                "and Brightline Logistics LLC, a California limited liability "
                "company with offices at 1200 Harbor Boulevard, Oakland, "
                "California (the \"Client\").",
            ),
            (
                "2. Scope of Services",
                "Provider shall perform the data analytics and reporting services "
                "described in one or more statements of work executed by the "
                "parties (each, a \"Statement of Work\"). Each Statement of Work "
                "shall be governed by the terms of this Agreement. In the event "
                "of a conflict between this Agreement and a Statement of Work, "
                "this Agreement shall control unless the Statement of Work "
                "expressly states otherwise.",
            ),
            (
                "3. Term and Termination",
                "This Agreement shall commence on the Effective Date and continue "
                "for an initial term of twenty-four (24) months. Thereafter it "
                "shall automatically renew for successive twelve (12) month "
                "periods unless either party provides written notice of "
                "non-renewal at least sixty (60) days prior to the end of the "
                "then-current term.\n\nEither party may terminate this Agreement "
                "for material breach if such breach remains uncured thirty (30) "
                "days after written notice describing the breach in reasonable "
                "detail.",
            ),
            (
                "4. Fees and Payment",
                "Client shall pay Provider the fees set forth in each Statement "
                "of Work. Unless otherwise specified, Provider shall invoice "
                "Client monthly, and payment shall be due within thirty (30) days "
                "of the invoice date. Late payments shall accrue interest at the "
                "rate of one and one-half percent (1.5%) per month or the maximum "
                "rate permitted by law, whichever is lower.",
            ),
            (
                "5. Confidentiality",
                "Each party may disclose Confidential Information to the other "
                "party solely for the purpose of performing under this Agreement. "
                "The receiving party shall protect such information using at "
                "least the same degree of care it uses to protect its own "
                "confidential information, and in no event less than a reasonable "
                "degree of care. These obligations shall survive termination of "
                "this Agreement for a period of five (5) years.",
            ),
            (
                "6. Limitation of Liability",
                "Except for breaches of confidentiality or indemnification "
                "obligations, neither party shall be liable for any indirect, "
                "incidental, special, or consequential damages. The total "
                "aggregate liability of either party under this Agreement shall "
                "not exceed the total fees paid or payable by Client during the "
                "twelve (12) months preceding the event giving rise to the "
                "claim.",
            ),
            (
                "7. Governing Law",
                "This Agreement shall be governed by and construed in accordance "
                "with the laws of the State of California, without regard to its "
                "conflict-of-laws principles. The parties consent to the "
                "exclusive jurisdiction of the state and federal courts located "
                "in San Francisco County, California.",
            ),
        ],
    ),
    (
        "mutual_nda.pdf",
        "MUTUAL NON-DISCLOSURE AGREEMENT",
        [
            (
                "1. Purpose",
                "This Mutual Non-Disclosure Agreement (the \"Agreement\") is made "
                "effective as of March 3, 2026 between Cobalt Robotics Corp. and "
                "Vertex Capital Partners LP (each a \"Party\" and together the "
                "\"Parties\") to facilitate discussions regarding a potential "
                "investment and commercial relationship (the \"Purpose\").",
            ),
            (
                "2. Definition of Confidential Information",
                "\"Confidential Information\" means any non-public information "
                "disclosed by one Party to the other, whether orally, in writing, "
                "or by inspection of tangible objects, that is designated as "
                "confidential or that reasonably should be understood to be "
                "confidential given the nature of the information and the "
                "circumstances of disclosure, including business plans, financial "
                "data, product roadmaps, and customer lists.",
            ),
            (
                "3. Obligations of the Receiving Party",
                "The receiving Party shall: (a) use the Confidential Information "
                "solely for the Purpose; (b) not disclose it to any third party "
                "without prior written consent; and (c) limit access to those of "
                "its employees, advisors, and representatives who have a need to "
                "know and who are bound by confidentiality obligations no less "
                "protective than those contained herein.",
            ),
            (
                "4. Exclusions",
                "Confidential Information does not include information that: (a) "
                "is or becomes publicly available through no fault of the "
                "receiving Party; (b) was rightfully known to the receiving Party "
                "prior to disclosure; (c) is rightfully obtained from a third "
                "party without restriction; or (d) is independently developed "
                "without use of the disclosing Party's Confidential Information.",
            ),
            (
                "5. Term",
                "This Agreement shall remain in effect for two (2) years from the "
                "effective date. The confidentiality obligations with respect to "
                "any Confidential Information shall survive for three (3) years "
                "following its disclosure.",
            ),
            (
                "6. No License",
                "Nothing in this Agreement grants either Party any right, title, "
                "or interest in the Confidential Information of the other Party, "
                "except the limited right to use it for the Purpose. All "
                "Confidential Information remains the property of the disclosing "
                "Party.",
            ),
        ],
    ),
    (
        "software_license_agreement.pdf",
        "SOFTWARE LICENSE AGREEMENT",
        [
            (
                "1. Grant of License",
                "Subject to the terms of this Software License Agreement (the "
                "\"Agreement\"), Helios Software Ltd. (the \"Licensor\") grants to "
                "Maple Grove Health Systems (the \"Licensee\") a non-exclusive, "
                "non-transferable license to install and use the Helios "
                "Scheduling Platform (the \"Software\") for the Licensee's "
                "internal business operations.",
            ),
            (
                "2. Restrictions",
                "The Licensee shall not, and shall not permit any third party to: "
                "(a) sublicense, sell, or distribute the Software; (b) reverse "
                "engineer, decompile, or disassemble the Software except to the "
                "extent permitted by applicable law; or (c) remove or alter any "
                "proprietary notices contained in the Software.",
            ),
            (
                "3. Fees and Renewal",
                "The Licensee shall pay an annual subscription fee of "
                "ninety-six thousand dollars ($96,000), invoiced annually in "
                "advance. The license term is one (1) year and shall "
                "automatically renew for additional one-year terms unless either "
                "party gives written notice of non-renewal at least forty-five "
                "(45) days before the renewal date.",
            ),
            (
                "4. Support and Maintenance",
                "During the license term, the Licensor shall provide standard "
                "support during business hours and shall make available updates "
                "and bug fixes as they are released. Critical issues affecting "
                "production availability shall receive a response within four (4) "
                "business hours.",
            ),
            (
                "5. Warranty and Disclaimer",
                "The Licensor warrants that the Software will perform "
                "substantially in accordance with its published documentation "
                "for a period of ninety (90) days. Except for this limited "
                "warranty, the Software is provided \"as is\" without warranties "
                "of any kind, whether express or implied.",
            ),
            (
                "6. Indemnification",
                "The Licensor shall defend and indemnify the Licensee against "
                "third-party claims that the Software infringes a valid United "
                "States patent or copyright, provided the Licensee promptly "
                "notifies the Licensor of the claim and grants reasonable "
                "cooperation in the defense.",
            ),
            (
                "7. Termination",
                "Either party may terminate this Agreement upon thirty (30) days "
                "written notice of an uncured material breach. Upon termination, "
                "the Licensee shall cease all use of the Software and destroy or "
                "return all copies in its possession.",
            ),
        ],
    ),
]


def generate_all(output_dir: str) -> list[str]:
    """Generate every sample contract; return the list of written paths."""
    os.makedirs(output_dir, exist_ok=True)
    written: list[str] = []
    for filename, title, sections in SAMPLE_CONTRACTS:
        path = os.path.join(output_dir, filename)
        write_pdf(path, title, sections)
        written.append(path)
        print(f"  wrote {path}")
    return written


if __name__ == "__main__":
    samples_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples"
    )
    print(f"Generating sample contracts into {samples_dir} ...")
    generate_all(samples_dir)
    print("Done.")
