from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = ROOT_DIR / "templates"
OUTPUT_DIR = ROOT_DIR / "output"
CONFIG_PATH = ROOT_DIR / "config.json"
DEFAULT_EURO_PER_KM = Decimal("0.26")


@dataclass(frozen=True)
class ReimbursementType:
    code: str
    label: str
    token_amount: Decimal


@dataclass(frozen=True)
class ReimbursementData:
    collaboration_type: str
    manifestazione: str
    partito_da: str
    luogo_manifestazione: str
    data_manifestazione: str
    luogo_firma: str
    km_percorsi: Decimal | None
    importo_autostradale: Decimal | None
    importo_lordo_periodo: Decimal | None


@dataclass(frozen=True)
class ReimbursementConfig:
    comitato_regionale: str
    settore_convocazione: str
    cognome: str
    nome: str
    nato_a: str
    nato_prov: str
    nato_il: str
    residente_a: str
    cap: str
    via: str
    prov: str
    tel: str
    email: str
    tessera_n: str
    codice_fiscale: str
    designato_quale_mb: str
    designato_quale_rapp: str
    costo_km: Decimal
    data_stipula_contratto: str
    path_firma: str
    iban: str
    targa: str


REIMBURSEMENT_TYPES: dict[str, ReimbursementType] = {
    "1": ReimbursementType(
        code="minibasket",
        label="MINIBASKET",
        token_amount=Decimal("25.00"),
    ),
    "2": ReimbursementType(
        code="rappresentativa",
        label="RAPPRESENTATIVA",
        token_amount=Decimal("30.00"),
    ),
}

TEMPLATE_FILENAME = "rimborso.pdf"
COLLABORATION_COCOCO = "cococo"
COLLABORATION_OCCASIONALE = "occasionale"


def main() -> None:
    config = load_config(CONFIG_PATH)
    reimbursement_type = choose_reimbursement_type()
    data = collect_user_data()
    amounts = calculate_amounts(
        km_percorsi=data.km_percorsi,
        importo_autostradale=data.importo_autostradale,
        token_amount=reimbursement_type.token_amount,
        costo_km=config.costo_km,
    )

    output_path = build_output_path(data.manifestazione)
    template_path = TEMPLATES_DIR / TEMPLATE_FILENAME

    create_filled_pdf(
        template_path=template_path,
        output_path=output_path,
        config=config,
        data=data,
        reimbursement_code=reimbursement_type.code,
        token_amount=reimbursement_type.token_amount,
        amounts=amounts,
    )

    print("\n✅ Rimborso creato con successo")
    print(f"Tipo: {reimbursement_type.label}")
    print(f"File generato: {output_path}")


def choose_reimbursement_type() -> ReimbursementType:
    print("Scegli il tipo di rimborso:")
    print("1) MINIBASKET")
    print("2) RAPPRESENTATIVA")

    while True:
        selection = input("Inserisci 1 o 2: ").strip()
        if selection in REIMBURSEMENT_TYPES:
            return REIMBURSEMENT_TYPES[selection]

        print("Scelta non valida. Devi inserire solo 1 o 2.")


def collect_user_data() -> ReimbursementData:
    today = format_date(date.today())
    collaboration_type = choose_collaboration_type()

    manifestazione = prompt_text("Richiesta nome manifestazione")
    partito_da = prompt_text("Da dove parte (comune di residenza)")
    luogo_manifestazione = prompt_text("Luogo della manifestazione")
    data_manifestazione = prompt_text_with_default("Data della manifestazione (gg/mm/aaaa)", today)
    km_percorsi = prompt_optional_decimal("Km percorsi")
    importo_autostradale = prompt_optional_decimal("Importo autostradale")
    importo_lordo_periodo = prompt_optional_decimal("Importo lordo guadagnato fin'ora (sezione autocertificazione)")
    luogo_firma = prompt_text_with_default("Luogo firma", "Trento")

    return ReimbursementData(
        collaboration_type=collaboration_type,
        manifestazione=manifestazione,
        partito_da=partito_da,
        luogo_manifestazione=luogo_manifestazione,
        data_manifestazione=data_manifestazione,
        luogo_firma=luogo_firma,
        km_percorsi=km_percorsi,
        importo_autostradale=importo_autostradale,
        importo_lordo_periodo=importo_lordo_periodo,
    )


def choose_collaboration_type() -> str:
    print("\nSeleziona tipologia collaborazione:")
    print("1) CO.CO.CO. (Ordinario/Sportivo/Amm. Gest.)")
    print("2) Occasionale ordinario")

    while True:
        selection = input("Inserisci 1 o 2: ").strip()
        if selection == "1":
            return COLLABORATION_COCOCO
        if selection == "2":
            return COLLABORATION_OCCASIONALE
        print("Scelta non valida. Devi inserire solo 1 o 2.")


def prompt_text(label: str) -> str:
    return input(f"{label}: ").strip()


def prompt_text_with_default(label: str, default: str) -> str:
    value = input(f"{label} (default: {default}): ").strip()
    return value if value else default


def prompt_optional_decimal(label: str) -> Decimal | None:
    while True:
        raw_value = input(f"{label} (vuoto = campo non compilato): ").strip().replace(",", ".")
        if raw_value == "":
            return None

        try:
            value = Decimal(raw_value)
        except InvalidOperation:
            print("Valore non valido. Inserisci un numero (es: 12.50).")
            continue

        if value < 0:
            print("Il valore non può essere negativo.")
            continue

        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_amounts(
    km_percorsi: Decimal | None,
    importo_autostradale: Decimal | None,
    token_amount: Decimal,
    costo_km: Decimal,
) -> dict[str, Decimal]:
    km_value = km_percorsi if km_percorsi is not None else Decimal("0.00")
    autostrada_value = importo_autostradale if importo_autostradale is not None else Decimal("0.00")

    importo_km = (km_value * costo_km).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    totale_spese = (importo_km + autostrada_value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    totale_importo = (totale_spese + token_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "importo_km": importo_km,
        "totale_spese": totale_spese,
        "totale_importo": totale_importo,
    }


def create_filled_pdf(
    template_path: Path,
    output_path: Path,
    config: ReimbursementConfig,
    data: ReimbursementData,
    reimbursement_code: str,
    token_amount: Decimal,
    amounts: dict[str, Decimal],
) -> None:
    if not template_path.exists():
        raise FileNotFoundError(f"Template non trovato: {template_path}")

    reader = PdfReader(str(template_path), strict=False)
    writer = PdfWriter()

    overlay_path = output_path.with_suffix(".overlay.pdf")
    build_overlay_pdf(overlay_path, len(reader.pages), config, data, reimbursement_code, token_amount, amounts)

    overlay_reader = PdfReader(str(overlay_path))
    for index, page in enumerate(reader.pages):
        if index < len(overlay_reader.pages):
            page.merge_page(overlay_reader.pages[index])
        writer.add_page(page)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as out_file:
        writer.write(out_file)

    if overlay_path.exists():
        overlay_path.unlink()


def build_overlay_pdf(
    overlay_path: Path,
    template_pages: int,
    config: ReimbursementConfig,
    data: ReimbursementData,
    reimbursement_code: str,
    token_amount: Decimal,
    amounts: dict[str, Decimal],
) -> None:
    overlay_path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(overlay_path), pagesize=A4)
    pdf.setFont("Helvetica", 9)
    today = datetime.today().strftime("%d-%m-%Y")

    # PAGINA 1 - dati anagrafici/configurazione
    write_text(pdf, 334, 802, config.comitato_regionale)
    write_text(pdf, 510, 802, config.settore_convocazione)
    write_text(pdf, 120, 761, config.cognome)
    write_text(pdf, 286, 761, config.nome)
    write_text(pdf, 455, 761, config.nato_il)
    write_text(pdf, 75, 742, config.nato_a)
    write_text(pdf, 194, 742, config.nato_prov)
    write_text(pdf, 286, 742, config.residente_a)
    write_text(pdf, 410, 742, config.via)
    write_text(pdf, 165, 724, config.prov)
    write_text(pdf, 240, 724, config.tel)
    write_text(pdf, 390, 724, config.email)
    write_text(pdf, 172, 705, config.tessera_n)
    write_text(pdf, 275, 705, config.codice_fiscale)
    designato_quale = config.designato_quale_mb if reimbursement_code == "minibasket" else config.designato_quale_rapp
    write_text(pdf, 450, 705, designato_quale)

    # PAGINA 1 - sezione dati evento
    write_text(pdf, 175, 687, data.manifestazione)
    write_text(pdf, 390, 650, data.partito_da)
    # richiesto: lasciare vuota la riga "in data ... alle ore ... rientrato in data ... alle ..."
    write_text(pdf, 210, 613, data.luogo_manifestazione)
    write_text(pdf, 405, 613, data.data_manifestazione)

    # PAGINA 1 - sezione spese viaggio
    write_text(pdf, 195, 527, config.targa)
    write_optional_decimal(pdf, 278, 527, data.km_percorsi, decimals=0)
    write_text(pdf, 345, 527, format_decimal(config.costo_km, decimals=2))
    if data.km_percorsi is not None:
        write_text(pdf, 496, 527, format_currency(amounts["importo_km"]))
    write_optional_currency(pdf, 400, 478, data.importo_autostradale)
    if data.km_percorsi is not None or data.importo_autostradale is not None:
        write_text(pdf, 495, 415, format_currency(amounts["totale_spese"]))

    # PAGINA 1 - sezione gettone e totale
    write_text(pdf, 390, 182, format_currency(amounts["totale_importo"]))
    write_text(pdf, 125, 120, f"{data.luogo_firma}, {today}")

    # Scelta CO.CO.CO / Occasionale + gettone sulla riga scelta
    if data.collaboration_type == COLLABORATION_COCOCO:
        write_text(pdf, 66.9, 323.2, "X")
        write_text(pdf, 491.0, 306.4, format_currency(token_amount))
    else:
        write_text(pdf, 66.9, 280.7, "X")
        write_text(pdf, 491.0, 280.7, format_currency(token_amount))

    write_text(pdf, 491.0, 195, format_currency(token_amount))
    
    # Il/La Sig./Sig.ra ...
    write_text(pdf, 148.0, 159.0, f"{config.cognome} {config.nome}".strip())

    # IBAN
    write_text(pdf, 110.0, 83, config.iban)

    # Firma: più in alto e più a destra
    draw_signature_if_available(pdf, config.path_firma, x=415, y=110, width=120, height=32)

    if template_pages > 1:
        pdf.showPage()
        pdf.setFont("Helvetica", 9)

        # Sezione autocertificazione compilata solo per CO.CO.CO.
        if data.collaboration_type == COLLABORATION_COCOCO:
            write_text(pdf, 359.2, 776.2, config.comitato_regionale)
            write_text(pdf, 129.1, 756.0, f"{config.cognome} {config.nome}".strip())
            write_text(pdf, 341.5, 756.0, config.codice_fiscale)
            write_text(pdf, 55.0, 742.7, "X")  # in proprio
            
            birth_date = datetime.strptime(config.nato_il, "%d-%m-%Y")
            giorno = str(birth_date.day)
            mese = str(birth_date.month)
            anno = str(birth_date.year)
            write_text(pdf, 109.0, 681.5, config.nato_a)
            write_text(pdf, 196.0, 681.5, config.nato_prov)
            write_text(pdf, 245.0, 681.5, giorno)
            write_text(pdf, 265.0, 681.5, mese)
            write_text(pdf, 285.0, 681.5, anno)
            write_text(pdf, 380.0, 681.5, config.residente_a)
            write_text(pdf, 510.0, 681.5, config.cap)
            write_text(pdf, 60.0, 663.1, config.prov)
            write_text(pdf, 180.0, 663.1, config.via)
            write_text(pdf, 365.0, 663.1, config.codice_fiscale)

            write_text(pdf, 105, 633, config.data_stipula_contratto)

            # PAGINA 2 - date vicino alla firma
            write_text(pdf, 90, 168, today)
            write_text(pdf, 92, 94, today)
            draw_signature_if_available(pdf, config.path_firma, x=260, y=160, width=120, height=28)
            draw_signature_if_available(pdf, config.path_firma, x=260, y=90, width=120, height=28)

            # Compensi percepiti
            if data.importo_lordo_periodo is not None:
                write_text(pdf, 55.0, 348.6, "X")
                write_text(pdf, 310, 320, format_currency(data.importo_lordo_periodo))
            else:
                write_text(pdf, 55.0, 376.6, "X")

    # Pagine extra vuote dell'overlay se necessarie
    for _ in range(max(0, template_pages - 2)):
        pdf.showPage()

    pdf.save()


def write_text(pdf: canvas.Canvas, x: float, y: float, text: str) -> None:
    if text:
        pdf.drawString(x, y, text)


def write_optional_currency(pdf: canvas.Canvas, x: float, y: float, value: Decimal | None) -> None:
    if value is not None:
        write_text(pdf, x, y, format_currency(value))


def write_optional_decimal(pdf: canvas.Canvas, x: float, y: float, value: Decimal | None, decimals: int = 2) -> None:
    if value is not None:
        write_text(pdf, x, y, format_decimal(value, decimals=decimals))


def hide_area(pdf: canvas.Canvas, x: float, y: float, width: float, height: float) -> None:
    pdf.saveState()
    pdf.setFillColorRGB(1, 1, 1)
    pdf.rect(x, y, width, height, stroke=0, fill=1)
    pdf.restoreState()


def draw_signature_if_available(
    pdf: canvas.Canvas,
    signature_path: str,
    x: float,
    y: float,
    width: float,
    height: float,
) -> None:
    if not signature_path:
        return

    candidate_path = Path(signature_path)
    if not candidate_path.is_absolute():
        candidate_path = ROOT_DIR / signature_path

    if not candidate_path.exists():
        return

    pdf.drawImage(
        str(candidate_path),
        x,
        y,
        width=width,
        height=height,
        preserveAspectRatio=True,
        mask="auto",
    )


def load_config(path: Path) -> ReimbursementConfig:
    raw: dict[str, str] = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as file:
            loaded = json.load(file)
            if isinstance(loaded, dict):
                raw = {str(k): str(v) for k, v in loaded.items() if v is not None}

    return ReimbursementConfig(
        comitato_regionale=raw.get("comitato_regionale", ""),
        settore_convocazione=raw.get("settore_convocazione", ""),
        cognome=raw.get("cognome", ""),
        nome=raw.get("nome", ""),
        nato_a=raw.get("nato_a", ""),
        nato_prov=raw.get("nato_prov", ""),
        nato_il=raw.get("nato_il", ""),
        residente_a=raw.get("residente_a", ""),
        cap=raw.get("cap", raw.get("CAP", "")),
        via=raw.get("via", ""),
        prov=raw.get("prov", ""),
        tel=raw.get("tel", ""),
        email=raw.get("email", ""),
        tessera_n=raw.get("tessera_n", ""),
        codice_fiscale=raw.get("codice_fiscale", ""),
        designato_quale_mb=raw.get("designato_quale_mb", raw.get("designato_quale", "")),
        designato_quale_rapp=raw.get("designato_quale_rapp", raw.get("designato_quale", "")),
        costo_km=parse_decimal_or_default(raw.get("costo_km", ""), DEFAULT_EURO_PER_KM),
        data_stipula_contratto=raw.get("data_stipula_contratto", ""),
        path_firma=raw.get("path_firma", ""),
        iban=raw.get("iban", raw.get("IBAN", "")),
        targa=raw.get("targa", raw.get("TARGA", "")),
    )


def parse_decimal_or_default(value: str, default: Decimal) -> Decimal:
    normalized = value.strip().replace(",", ".")
    if not normalized:
        return default

    try:
        parsed = Decimal(normalized)
    except InvalidOperation:
        return default

    if parsed <= 0:
        return default

    return parsed.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def build_output_path(manifestazione: str) -> Path:
    event_part = sanitize_filename_part(manifestazione) or "evento"
    filename = f"Fravezzi_Mattia_{event_part}.pdf"
    return OUTPUT_DIR / filename


def sanitize_filename_part(value: str) -> str:
    allowed_chars = []
    for char in value.strip().replace(" ", "_"):
        if char.isalnum() or char in {"_", "-"}:
            allowed_chars.append(char)

    normalized = "".join(allowed_chars)
    while "__" in normalized:
        normalized = normalized.replace("__", "_")

    return normalized.strip("_")


def format_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def format_decimal(value: Decimal, decimals: int = 2) -> str:
    quantizer = Decimal("1") if decimals == 0 else Decimal("1." + "0" * decimals)
    return str(value.quantize(quantizer, rounding=ROUND_HALF_UP))


def format_currency(value: Decimal) -> str:
    normalized = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(normalized, "f")


if __name__ == "__main__":
    main()
