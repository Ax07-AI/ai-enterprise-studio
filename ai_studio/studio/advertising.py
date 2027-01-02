"""Création bornée d'un montage publicitaire texte, sans média ni fournisseur."""
from .models import TICKS, Conflict, fields, ident, new_document, require, validate

SLOTS = {
    15: ((0, 3), (3, 8), (11, 4)),
    30: ((0, 5), (5, 12), (17, 7), (24, 6)),
}
TRACKS = (("video", "Visuels"), ("text", "Titres publicitaires"), ("narration", "Voix off"))


def create(store, payload):
    fields(payload, ("project_id", "document"))
    pid = ident(payload["project_id"])
    doc = payload["document"]
    # Validation du vrai contrat de montage, y compris les identifiants uniques.
    validate(doc, {})
    require(doc["schema_version"] == 2 and not doc["archived"] and not doc["asset_ids"],
            "Projet publicitaire texte uniquement")
    require(doc["settings"] in [new_document("Publicité", p)["settings"]
                               for p in ("16:9", "9:16", "1:1")], "Format publicitaire invalide")
    tracks = doc["tracks"]
    require(len(tracks) == len(TRACKS), "Pistes publicitaires invalides")
    for track, (kind, name) in zip(tracks, TRACKS):
        require(track["type"] == kind and track["name"] == name
                and not any(track[k] for k in ("locked", "muted", "hidden")),
                "Piste publicitaire invalide")
        if kind != "text":
            require(not track["clips"], "Aucun média autorisé lors de cette création")
    clips = tracks[1]["clips"]
    require(any([(c["start"], c["duration"]) for c in clips] ==
                [(start * TICKS, duration * TICKS) for start, duration in slots]
                for slots in SLOTS.values()), "Découpage publicitaire invalide")
    require(all(len(c["text"]) <= 120 for c in clips), "Titre publicitaire trop long")
    with store.transaction(True) as conn:
        if conn.execute("SELECT 1 FROM studio_projects WHERE id=?", (pid,)).fetchone():
            raise Conflict("Projet déjà enregistré : ouvre le projet existant, aucun remplacement")
        return store._create(conn, doc, project_id=pid)
