import json
import argparse


def main():
    parser = argparse.ArgumentParser(description="Convertit un fichier JSONL en JSON formaté.")
    parser.add_argument(
        "--input",
        required=True,
        help="Chemin du fichier JSONL d'entrée"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Chemin du fichier JSON de sortie"
    )
    args = parser.parse_args()

    formatted_data = []
    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():  # ignore les lignes vides
                try:
                    formatted_data.append(json.loads(line))
                except Exception as e:
                    print(f"Erreur lors du formatage : {e}")
                    continue

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(formatted_data, f, ensure_ascii=False, indent=2)

    print(f"Le fichier {args.input} a été formaté et enregistré sous {args.output}")


if __name__ == "__main__":
    main()
