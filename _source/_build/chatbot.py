#!/usr/bin/env python3
"""Frage-Bot: Suchindex und Texte je Sprachregion → <region>/assets/search-index.json.

Wird von build_regions.py aufgerufen, NACHDEM die Seiten einer Region übersetzt sind – der Bot
durchsucht also die Inhalte in der Sprache der Region (inkl. Modulseiten). Oberfläche, Vorschläge
und Kurzantworten (FAQ) stehen hier je Sprache; regionale Angaben (Sekretariat, Module,
Fachgebiete) kommen aus den Daten der Region, damit nichts doppelt gepflegt werden muss.
Alles läuft im Browser: Fragen verlassen die Website nicht.

Aufruf (durch build_regions.py):  BIZGEO_REGION=fr python3 chatbot.py <verzeichnis> '<sekretariat-json>'
"""
import html, json, pathlib, re, sys

import daten

SEITEN = {
    "de": {"index.html": "Startseite", "fachausweis.html": "Eidg. Fachausweis", "weiterbildung.html": "Weiterbildung",
           "veranstaltungen.html": "Veranstaltungen", "ueber-uns.html": "Über uns", "anmeldung.html": "Anmeldung",
           "kontakt.html": "Kontakt", "datenschutz.html": "Datenschutz", "impressum.html": "Impressum"},
    "fr": {"index.html": "Accueil", "fachausweis.html": "Brevet fédéral", "weiterbildung.html": "Perfectionnement",
           "veranstaltungen.html": "Événements", "ueber-uns.html": "À propos", "anmeldung.html": "Inscription",
           "kontakt.html": "Contact", "datenschutz.html": "Protection des données", "impressum.html": "Mentions légales"},
    "it": {"index.html": "Pagina iniziale", "fachausweis.html": "Attestato professionale federale",
           "weiterbildung.html": "Perfezionamento", "veranstaltungen.html": "Eventi", "ueber-uns.html": "Chi siamo",
           "anmeldung.html": "Iscrizione", "kontakt.html": "Contatto", "datenschutz.html": "Protezione dei dati",
           "impressum.html": "Note legali"},
}

UI = {
    "de": {"fab": "Fragen stellen", "dialog": "Frage-Bot", "titel": "Fragen zu BIZ Geo?",
           "untertitel": "Antworten aus den Inhalten dieser Website", "schliessen": "Schliessen",
           "platzhalter": "Frage eingeben …", "eingabe": "Ihre Frage", "senden": "Senden",
           "gruss": "Grüezi! Ich beantworte Fragen rund um BIZ Geo anhand der Website. Was möchten Sie wissen?",
           "laden": "Einen Moment, ich lade noch die Inhalte …",
           "nichts": "Dazu finde ich auf der Website keine passende Stelle. Für persönliche Auskünfte hilft das "
                     "Sekretariat gern weiter.",
           "kontakt": "Kontakt", "auch": "Auch relevant: ", "mehr": "Mehr dazu",
           "vorschlaege": ["Was kostet der Lehrgang?", "Wie lange dauert die Ausbildung?",
                           "Welche Voraussetzungen brauche ich?", "Wie melde ich mich an?"]},
    "fr": {"fab": "Poser une question", "dialog": "Assistant de questions", "titel": "Des questions sur BIZ Geo ?",
           "untertitel": "Réponses tirées du contenu de ce site", "schliessen": "Fermer",
           "platzhalter": "Saisir une question …", "eingabe": "Votre question", "senden": "Envoyer",
           "gruss": "Bonjour ! Je réponds aux questions sur BIZ Geo à partir du contenu de ce site. "
                    "Que souhaitez-vous savoir ?",
           "laden": "Un instant, je charge encore le contenu …",
           "nichts": "Je ne trouve pas de passage correspondant sur le site. Pour des renseignements personnels, "
                     "le secrétariat vous aide volontiers.",
           "kontakt": "Contact", "auch": "Voir aussi : ", "mehr": "En savoir plus",
           "vorschlaege": ["Combien coûte la filière ?", "Combien de temps dure la formation ?",
                           "Quelles sont les conditions d’admission ?", "Comment m’inscrire ?"]},
    "it": {"fab": "Fare una domanda", "dialog": "Assistente per le domande", "titel": "Domande su BIZ Geo?",
           "untertitel": "Risposte tratte dai contenuti di questo sito", "schliessen": "Chiudi",
           "platzhalter": "Inserire una domanda …", "eingabe": "La vostra domanda", "senden": "Invia",
           "gruss": "Buongiorno! Rispondo alle domande su BIZ Geo in base ai contenuti del sito. "
                    "Che cosa desiderate sapere?",
           "laden": "Un momento, sto ancora caricando i contenuti …",
           "nichts": "Non trovo un passaggio adatto sul sito. Per informazioni personali la segreteria vi aiuta "
                     "volentieri.",
           "kontakt": "Contatto", "auch": "Vedi anche: ", "mehr": "Maggiori informazioni",
           "vorschlaege": ["Quanto costa il ciclo di formazione?", "Quanto dura la formazione?",
                           "Quali sono i requisiti?", "Come mi iscrivo?"]},
}

# Wörter, die bei der Suche nicht zählen (nach dem Vereinfachen ohne Akzente geschrieben)
STOP = {
    "de": "und oder der die das ein eine einen dem den des ist sind war wie was wann wo wer warum wieviel viele viel "
          "fur mit von zu im in an auf es sich auch als bei aus nach uber um noch nur man kann muss soll wird werden "
          "haben hat ich du wir ihr sie mein dein unser euer welche welcher welches ob gibt mich mir dir uns bitte "
          "danke hallo gruezi",
    "fr": "le la les un une des du de d l et ou est sont a au aux en dans sur pour par avec que qui quoi quel quelle "
          "quels quelles comment combien quand ou pourquoi je tu il elle nous vous ils elles mon ma mes votre vos "
          "notre nos ce cette ces se s y ne pas plus bonjour merci est-ce",
    "it": "il lo la i gli le un uno una di del della dei delle da dal dalla in nel nella su sul sulla per con e o "
          "che chi cosa come quanto quanta quanti quante quando dove perche io tu lui lei noi voi loro mio mia mie "
          "miei vostro vostra nostro nostra si ci mi ti non piu buongiorno ciao grazie",
}


def faq(lang, f):
    """Kurzantworten je Sprache; f = regionale Fakten (Sekretariat, Module, Fachgebiete)."""
    s = f["sekretariat"]
    erreichbar = " · ".join(x for x in (s.get("tel"), s.get("mail")) if x)
    if lang == "fr":
        return [
            {"k": ["cout", "couts", "prix", "tarif", "frais", "payer", "subvention"],
             "a": "Les coûts figurent sur les pages des modules et des cours. Pour la préparation à l’examen "
                  "professionnel fédéral, la Confédération verse des subventions (SEFRI).",
             "url": "fachausweis.html#ueberblick"},
            {"k": ["duree", "dure", "longtemps", "ans", "annees"],
             "a": "La filière dure environ deux ans et se suit en cours d’emploi.", "url": "fachausweis.html#ueberblick"},
            {"k": ["condition", "conditions", "admission", "prealable", "cfc", "exigence"],
             "a": "Il faut un CFC de géomaticien·ne ou une qualification équivalente avec expérience professionnelle.",
             "url": "fachausweis.html#ueberblick"},
            {"k": ["inscrire", "inscription", "inscris", "reserver"],
             "a": "L’inscription se fait en ligne – pour toute la filière, pour des modules ou pour des cours individuels.",
             "url": "anmeldung.html"},
            {"k": ["contact", "telephone", "mail", "joindre", "secretariat", "adresse"],
             "a": f"Le secrétariat ({s['name']}) est joignable à : {erreichbar}.", "url": "kontakt.html"},
            {"k": ["module", "modules", "base", "option"],
             "a": f"La filière comprend {f['n_basis']} modules de base ({f['basis']}) et {f['n_wahl']} modules à option "
                  f"({f['wahl']}). Chaque module peut aussi être suivi séparément.",
             "url": "fachausweis.html#basismodule"},
            {"k": ["examen", "professionnel", "brevet", "qsk"],
             "a": "L’examen professionnel fédéral est organisé par la Commission d’assurance qualité (QSK). "
                  "L’inscription se fait sur le portail de l’association faîtière.",
             "url": "fachausweis.html#berufspruefung"},
            {"k": ["date", "dates", "calendrier", "agenda", "prochain"],
             "a": "Toutes les dates figurent dans le calendrier des événements.", "url": "veranstaltungen.html"},
            {"k": ["cours", "perfectionnement", "formation continue"],
             "a": f"En plus de la filière, des cours individuels sont proposés dans {f['n_fg']} domaines.",
             "url": "weiterbildung.html#fachgebiete"},
            {"k": ["employeur", "entreprise", "collaborateurs", "formateur"],
             "a": "Pour les entreprises : formation en cours d’emploi, reconnue au niveau fédéral, dans toutes les "
                  "régions linguistiques et soutenue par des subventions fédérales.",
             "url": "weiterbildung.html#arbeitgeber"},
        ]
    if lang == "it":
        return [
            {"k": ["costo", "costi", "prezzo", "tassa", "pagare", "contributi"],
             "a": "I costi figurano sulle pagine dei moduli e dei corsi. Per la preparazione all’esame di professione "
                  "federale la Confederazione versa contributi (SEFRI).",
             "url": "fachausweis.html#ueberblick"},
            {"k": ["durata", "dura", "anni", "tempo"],
             "a": "Il ciclo di formazione dura circa due anni e si frequenta parallelamente al lavoro.",
             "url": "fachausweis.html#ueberblick"},
            {"k": ["requisiti", "requisito", "ammissione", "condizioni", "afc"],
             "a": "Serve un AFC di geomatica/geomatico o una qualifica equivalente con esperienza professionale.",
             "url": "fachausweis.html#ueberblick"},
            {"k": ["iscrivo", "iscrizione", "iscrivere", "iscriversi", "prenotare"],
             "a": "L’iscrizione avviene online – per l’intero ciclo, per singoli moduli o per corsi singoli.",
             "url": "anmeldung.html"},
            {"k": ["contatto", "telefono", "mail", "raggiungere", "segreteria", "indirizzo"],
             "a": f"La segreteria ({s['name']}) è raggiungibile a: {erreichbar}.", "url": "kontakt.html"},
            {"k": ["modulo", "moduli", "obbligatori", "scelta"],
             "a": f"Il ciclo comprende {f['n_basis']} moduli di base ({f['basis']}) e {f['n_wahl']} moduli a scelta "
                  f"({f['wahl']}). Ogni modulo è prenotabile anche singolarmente.",
             "url": "fachausweis.html#basismodule"},
            {"k": ["esame", "professione", "attestato", "qsk"],
             "a": "L’esame di professione federale è organizzato dalla Commissione per la garanzia della qualità (QSK). "
                  "L’iscrizione avviene sul portale dell’associazione mantello.",
             "url": "fachausweis.html#berufspruefung"},
            {"k": ["data", "date", "calendario", "prossimo", "prossimi"],
             "a": "Tutte le date sono nel calendario degli eventi.", "url": "veranstaltungen.html"},
            {"k": ["corso", "corsi", "perfezionamento"],
             "a": f"Oltre al ciclo di formazione ci sono corsi singoli in {f['n_fg']} ambiti specialistici.",
             "url": "weiterbildung.html#fachgebiete"},
            {"k": ["datore", "azienda", "ditta", "collaboratori", "formatore"],
             "a": "Per le aziende: formazione parallela al lavoro, riconosciuta a livello federale, in tutte le regioni "
                  "linguistiche e sostenuta da contributi federali.",
             "url": "weiterbildung.html#arbeitgeber"},
        ]
    return [
        {"k": ["kosten", "preis", "gebuhr", "teuer", "bezahlen", "bundesbeitrag"],
         "a": "Die Kosten stehen auf den Modul- und Kursseiten. Für die Vorbereitung auf die eidgenössische "
              "Berufsprüfung gibt es Bundesbeiträge des SBFI.",
         "url": "fachausweis.html#ueberblick"},
        {"k": ["dauer", "dauert", "lange", "jahre"],
         "a": "Der Lehrgang dauert rund zwei Jahre und ist berufsbegleitend aufgebaut.", "url": "fachausweis.html#ueberblick"},
        {"k": ["voraussetzung", "zulassung", "bedingung", "efz", "anforderung"],
         "a": "Vorausgesetzt wird ein EFZ als Geomatiker/in oder eine gleichwertige Qualifikation mit Berufspraxis.",
         "url": "fachausweis.html#ueberblick"},
        {"k": ["anmelden", "anmeldung", "einschreiben", "buchen"],
         "a": "Die Anmeldung läuft online – für den gesamten Lehrgang, für einzelne Module oder für Einzelkurse.",
         "url": "anmeldung.html"},
        {"k": ["kontakt", "telefon", "email", "mail", "erreichen", "sekretariat", "adresse"],
         "a": f"Das Sekretariat ({s['name']}) erreichen Sie unter {erreichbar}.", "url": "kontakt.html"},
        {"k": ["modul", "module", "basismodul", "wahlmodul"],
         "a": f"Der Lehrgang umfasst {f['n_basis']} Basismodule ({f['basis']}) und {f['n_wahl']} Wahlmodule "
              f"({f['wahl']}). Jedes Modul ist auch einzeln als Weiterbildung buchbar.",
         "url": "fachausweis.html#basismodule"},
        {"k": ["prufung", "berufsprufung", "fachausweis", "qsk"],
         "a": "Die eidgenössische Berufsprüfung verantwortet die Qualitätssicherungskommission (QSK). Angemeldet wird "
              "über das Portal des Trägervereins.",
         "url": "fachausweis.html#berufspruefung"},
        {"k": ["termin", "termine", "datum", "kalender", "wann"],
         "a": "Alle Termine stehen im Veranstaltungskalender.", "url": "veranstaltungen.html"},
        {"k": ["kurs", "weiterbildung", "einzelkurs", "kurse"],
         "a": f"Neben dem Lehrgang gibt es einzeln buchbare Kurse in {f['n_fg']} Fachgebieten.",
         "url": "weiterbildung.html#fachgebiete"},
        {"k": ["arbeitgeber", "betrieb", "firma", "mitarbeitende", "berufsbildner"],
         "a": "Für Betriebe ist die Weiterbildung berufsbegleitend, eidgenössisch anerkannt, in allen Sprachregionen "
              "verfügbar und über Bundesbeiträge gefördert.",
         "url": "weiterbildung.html#arbeitgeber"},
    ]


def text_ohne_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def abschnitte(seite):
    """Jeder <section> mit Überschrift wird ein Eintrag (Titel, Text, Anker)."""
    out = []
    for sec in re.findall(r"<section\b[^>]*>.*?</section>", seite, flags=re.S):
        m_id = re.search(r'id="([^"]+)"', sec.split(">", 1)[0])
        h = re.search(r"<h[12][^>]*>(.*?)</h[12]>", sec, flags=re.S)
        teile = re.findall(r"<(?:p|li|span|dd|summary)\b[^>]*>(.*?)</(?:p|li|span|dd|summary)>", sec, flags=re.S)
        out.append({"title": text_ohne_tags(h.group(1)) if h else "", "text": text_ohne_tags(" ".join(teile)),
                    "anchor": m_id.group(1) if m_id else ""})
    return out


def index_aus(verz, lang):
    seiten = dict(SEITEN[lang])
    for p in sorted(verz.glob("modul-*.html")):
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", p.read_text(encoding="utf-8"), re.S)
        seiten[p.name] = text_ohne_tags(h1.group(1)) if h1 else p.stem
    eintraege = []
    for name, label in seiten.items():
        fp = verz / name
        if not fp.exists():
            continue
        doc = fp.read_text(encoding="utf-8")
        start = doc.find('<main id="inhalt">')
        ende = doc.find("</main>")
        if start >= 0 and ende > start:            # Navigation und Footer nicht mitindexieren
            doc = doc[start:ende]
        for a in abschnitte(doc):
            if len(a["title"]) + len(a["text"]) < 12:
                continue
            eintraege.append({"page": label, "url": name + ("#" + a["anchor"] if a["anchor"] else ""),
                              "title": a["title"] or label, "text": a["text"][:900]})
    return eintraege


def bereich(codes):
    return f"{codes[0]}–{codes[-1]}" if codes else ""


if __name__ == "__main__":
    verz, sek = pathlib.Path(sys.argv[1]), json.loads(sys.argv[2])
    lang = daten.REGION
    module = daten.module().values()
    basis = [m["code"] for m in module if m["kind"] == "basis"]
    wahl = [m["code"] for m in module if m["kind"] == "wahl"]
    fakten = {"sekretariat": sek, "n_basis": len(basis), "basis": bereich(basis), "n_wahl": len(wahl),
              "wahl": bereich(wahl), "n_fg": len(daten.fachgebiete())}
    daten_json = {"lang": lang, "ui": UI[lang], "stop": STOP[lang], "faq": faq(lang, fakten),
                  "index": index_aus(verz, lang)}
    ziel = verz / "assets" / "search-index.json"
    ziel.write_text(json.dumps(daten_json, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  Frage-Bot /{lang}/: {len(daten_json['index'])} Abschnitte, {len(daten_json['faq'])} Kurzantworten")
