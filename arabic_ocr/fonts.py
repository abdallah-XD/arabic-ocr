"""Which font files are for learning and which are kept for the tests. The fonts themselves are not part of the project."""
from pathlib import Path

TRAIN = {
    "Arial": ["arial.ttf", "arialbd.ttf"], "Andalus": ["andlso.ttf"], "Calibri": ["calibri.ttf", "calibrib.ttf", "calibril.ttf"], "Courier New": ["cour.ttf", "courbd.ttf"],
    "Sakkal Majalla": ["majalla.ttf", "majallab.ttf"], "Microsoft Sans Serif": ["micross.ttf"], "Microsoft Uighur": ["msuighur.ttf", "msuighub.ttf"],
    "Segoe UI": ["segoeui.ttf", "segoeuib.ttf", "segoeuil.ttf", "segoeuisl.ttf", "seguisb.ttf"], "Tahoma": ["tahoma.ttf", "tahomabd.ttf"], "Times New Roman": ["times.ttf", "timesbd.ttf"],
    "Traditional Arabic": ["trado.ttf", "tradbdo.ttf"],
    "IBM Plex Sans Arabic": ["IBMPlexSansArabic-Regular.ttf", "IBMPlexSansArabic-Medium.ttf", "IBMPlexSansArabic-SemiBold.ttf", "IBMPlexSansArabic-Bold.ttf"],
}
TEST = {
    "Simplified Arabic": ["simpo.ttf"], "Amiri": ["Amiri-Regular.ttf"], "Dubai": ["DUBAI-REGULAR.TTF"], "Cairo": ["Cairo-Variable.ttf"], "Arabic Typesetting": ["arabtype.ttf"],
}


def find(folders, part: str) -> dict[str, list[str]]:
    """The faces of each family that exist in these folders."""
    files = {file.name.lower(): str(file) for folder in folders for file in Path(folder).iterdir()}
    found = {family: [files[name.lower()] for name in names if name.lower() in files] for family, names in {"train": TRAIN, "test": TEST}[part].items()}
    found = {family: faces for family, faces in found.items() if faces}
    if not found:
        raise SystemExit("None of the fonts were found in the folders given")
    return found
