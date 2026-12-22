import argparse
from pathlib import Path

import pymupdf


DEMO_DOCUMENTS = {
    "bombeamento-rev-01.pdf": (
        (
            "ESPECIFICAÇÃO DO SISTEMA DE BOMBEAMENTO",
            "Projeto demonstrativo de engenharia",
            "",
            "Vazão de projeto: 80 m3/h",
            "Pressão de projeto: 10 bar",
            "Motor: 7.5 kW",
            "Prazo de entrega: 30 dias",
        ),
        (
            "RESPONSABILIDADES DE INSTALAÇÃO",
            "",
            "A contratada será responsável pela instalação do conjunto",
            "de bombeamento e pelos testes de campo.",
        ),
    ),
    "bombeamento-rev-02.pdf": (
        (
            "ESPECIFICAÇÃO DO SISTEMA DE BOMBEAMENTO",
            "Projeto demonstrativo de engenharia",
            "",
            "Vazão de projeto: 80 m3/h",
            "Pressão de projeto: 12 bar",
            "Motor: 7.5 kW",
            "Prazo de entrega: 30 dias",
        ),
        (
            "RESPONSABILIDADES DE INSTALAÇÃO",
            "",
            "A fornecedora será responsável pela instalação do conjunto",
            "de bombeamento e pelos testes de campo.",
        ),
    ),
}


def write_pdf(path: Path, pages: tuple[tuple[str, ...], ...]) -> None:
    document = pymupdf.open()
    try:
        document.set_metadata(
            {
                "title": "Especificação do sistema de bombeamento",
                "author": "Engineering Copilot - dados demonstrativos",
                "subject": "Documento técnico sintético para demonstração",
            }
        )
        for lines in pages:
            page = document.new_page()
            y_position = 72
            for line in lines:
                page.insert_text((72, y_position), line, fontsize=11)
                y_position += 20
        document.save(path, garbage=4, deflate=True)
    finally:
        document.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera PDFs sintéticos para demonstrar o Engineering Copilot."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1]
        / "demo-data"
        / "generated",
        help="Diretório de destino dos PDFs.",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for filename, pages in DEMO_DOCUMENTS.items():
        path = args.output_dir / filename
        write_pdf(path, pages)
        print(path)


if __name__ == "__main__":
    main()
