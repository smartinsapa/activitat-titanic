# Servidor FastAPI de l'activitat: API CRUD de viatgers del Titanic
# Es pot executar amb:  uv run fastapi dev main.py

from typing import Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# ---------- 1. DADES ----------
# Llegim el CSV amb pandas. Si el fitxer no existeix, mostrem un error i aturem el programa

DATASET_PATH = "datasets/titanic3.csv"
try:
    dataset = pd.read_csv(DATASET_PATH)
    print(f"✅ Dataset carregat correctament amb {len(dataset)} registres i {len(dataset.columns)} columnes.")
except FileNotFoundError:
    print(f"❌ No s'ha trobat el fitxer {DATASET_PATH}")
    raise

# Ens quedem només amb 7 columnes del CSV (n'hi ha 14)
dataset = dataset[["pclass", "survived", "name", "sex", "age", "fare", "embarked"]].copy()

# Posem noms de columna en català i traduïm el sexe
dataset.columns = ["classe", "supervivent", "nom", "sexe", "edat", "tarifa", "port"]
dataset["sexe"] = dataset["sexe"].map({"male": "home", "female": "dona"})

# Afegim una columna "id" fixa (1, 2, 3...) que no canvia quan esborrem registres
dataset.insert(0, "id", range(1, len(dataset) + 1))

# Canviem els valors buits (NaN) per None perquè JSON no els admet
dataset = dataset.replace({np.nan: None})

# Passem el dataset a una llista de diccionaris: cada viatger és un diccionari
# A partir d'aquí l'API treballa amb aquesta llista, no amb pandas
viatgers = dataset.to_dict("records")
print(f"✅ {len(viatgers)} viatgers preparats per a l'API.")
print(dataset.head(3))

# L'id que tindrà el proper viatger creat (sempre és nou, encara que esborrem)
proper_id = len(viatgers) + 1

# ---------- 2. API ----------
# Creem l'aplicació. El títol i la descripció apareixen a la documentació (/docs).

app = FastAPI(title="API del Titanic", description="Activitat CRUD de viatgers", version="1.0.0")


# GET /: retorna un missatge de benvinguda, el total de registres i l'enllaç a /docs
@app.get("/")
def inici():
    return {
        "missatge": "Benvingut a l'API del Titanic!",
        "total_registres": len(viatgers),
        "documentacio": "/docs",
    }


# ---------- 3. Models de validació (Pydantic) ----------
# El model Pydantic descriu quines dades ha d'enviar el client i amb quines restriccions
# Si les dades no les compleixen, FastAPI respon amb un error 422 sense que fem res
#   Field(...)        -> el camp és obligatori
#   Field(None, ...)  -> el camp és opcional (si no s'envia, val None)
#   ge / le           -> mínim i màxim (greater or equal / less or equal)
#   pattern           -> el text ha de complir una expressió regular
#   Optional[...]     -> el camp pot tenir un valor o None

class ViatgerNou(BaseModel):
    classe: int = Field(..., ge=1, le=3)
    supervivent: int = Field(..., ge=0, le=1)
    nom: str = Field(..., min_length=2)
    sexe: str = Field(..., pattern="^(home|dona)$")  # només "home" o "dona"
    edat: Optional[float] = Field(None, ge=0, le=120)
    tarifa: Optional[float] = Field(None, ge=0)
    port: Optional[str] = Field(None, pattern="^[CQS]$")  # només C, Q o S


# Model per al PATCH: tots els camps són opcionals, perquè només enviem els que volem canviar
# Les restriccions són les mateixes que a ViatgerNou

class ViatgerModificat(BaseModel):
    classe: Optional[int] = Field(None, ge=1, le=3)
    supervivent: Optional[int] = Field(None, ge=0, le=1)
    nom: Optional[str] = Field(None, min_length=2)
    sexe: Optional[str] = Field(None, pattern="^(home|dona)$")
    edat: Optional[float] = Field(None, ge=0, le=120)
    tarifa: Optional[float] = Field(None, ge=0)
    port: Optional[str] = Field(None, pattern="^[CQS]$")


# ---------- 4. FUNCIÓ AUXILIAR ----------
# Busca un viatger per id. Si no el troba, llança un error 404
# L'utilitzen el GET de detall, el PUT, el PATCH i el DELETE, així no repetim el codi

def buscar_viatger(id: int):
    for v in viatgers:
        if v["id"] == id:
            return v
    raise HTTPException(status_code=404, detail=f"No existeix cap viatger amb id {id}")


# ---------- 5. LLEGIR (amb filtres i paginació) ----------
# GET /viatgers: llista els viatgers amb filtres opcionals i paginació (skip i limit)
# Exemple: /viatgers?classe=1&supervivent=1&skip=0&limit=5

@app.get("/viatgers")
def llistar_viatgers(
    skip: int = Query(0, ge=0),  # quants registres saltem (per defecte 0)
    limit: int = Query(10, ge=1, le=100),  # quants en retornem com a màxim (entre 1 i 100)
    classe: Optional[int] = Query(None, ge=1, le=3),
    supervivent: Optional[int] = Query(None, ge=0, le=1),
    sexe: Optional[str] = None,
    cerca: Optional[str] = None,  # text a cercar dins del nom
):
    resultat = viatgers

    # Apliquem cada filtre només si l'usuari l'ha enviat
    if classe is not None:
        resultat = [v for v in resultat if v["classe"] == classe]
    if supervivent is not None:
        resultat = [v for v in resultat if v["supervivent"] == supervivent]
    if sexe:
        resultat = [v for v in resultat if v["sexe"] == sexe.lower()]
    if cerca:
        resultat = [v for v in resultat if cerca.lower() in v["nom"].lower()]

    return {
        "total": len(resultat),  # total que compleix els filtres (abans de paginar)
        "skip": skip,
        "limit": limit,
        "resultats": resultat[skip: skip + limit],  # només la pàgina demanada
    }


# ---------- 6. DETALL PER id ----------
# GET /viatgers/{id}: retorna un viatger pel seu id (404 si no existeix)

@app.get("/viatgers/{id}")
def detall_viatger(id: int):
    return buscar_viatger(id)


# ---------- 7. CREAR ----------
# POST /viatgers: crea un viatger nou validat amb Pydantic i li assigna un id

@app.post("/viatgers", status_code=201)  # 201 = Created
def crear_viatger(dades: ViatgerNou):
    global proper_id  # "global" perquè modifiquem una variable que està fora de la funció
    nou = {"id": proper_id, **dades.model_dump()}
    viatgers.append(nou)
    proper_id += 1
    return nou


# ---------- 8. MODIFICAR ----------
# PUT /viatgers/{id}: substitueix TOTES les dades del viatger (s'han d'enviar tots els camps)

@app.put("/viatgers/{id}")
def substituir_viatger(id: int, dades: ViatgerNou):
    viatger = buscar_viatger(id)
    viatger.update(dades.model_dump())  # update() canvia els camps; l'id no es toca
    return viatger


# PATCH /viatgers/{id}: modifica NOMÉS els camps enviats (la resta es queda igual)

@app.patch("/viatgers/{id}")
def modificar_viatger(id: int, dades: ViatgerModificat):
    viatger = buscar_viatger(id)
    # exclude_unset=True: només inclou els camps que el client ha enviat de veritat
    canvis = dades.model_dump(exclude_unset=True)
    viatger.update(canvis)
    return viatger


# ---------- 9. ELIMINAR ----------
# DELETE /viatgers/{id}: elimina el viatger amb aquest id (404 si no existeix)

@app.delete("/viatgers/{id}")
def eliminar_viatger(id: int):
    viatger = buscar_viatger(id)
    viatgers.remove(viatger)
    return {"missatge": f"Viatger {id} eliminat correctament"}