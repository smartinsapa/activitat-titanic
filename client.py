# Client Python de l'activitat: consumeix l'API FastAPI amb requests,
# analitza les dades amb pandas i genera gràfics amb matplotlib.
# Cal tenir el servidor en marxa abans:  uv run fastapi dev main.py
# Després, des d'un altre terminal:      uv run client.py

import matplotlib.pyplot as plt
import pandas as pd
import requests

URL = "http://localhost:8000"


# ---------- FUNCIONS ----------
# Fa una petició GET / per comprovar que el servidor està engegat

def comprovar_connexio():
    print(f"ℹ️ Utilitzant connexió HTTP a: {URL}")
    try:
        resposta = requests.get(f"{URL}/")
        print(f"✅ Connexió correcta: {resposta.json()['missatge']}")
        return True
    except requests.exceptions.ConnectionError:
        # Si el servidor no està engegat, requests llança aquest error
        print("❌ No es pot connectar amb el servidor. Està engegat?")
        return False


# Descarrega tots els viatgers demanant pàgines de 100 fins que no en queden
def descarregar_viatgers():
    tots = []
    skip = 0  # quants registres saltem
    limit = 100  # el servidor retorna 100 com a màxim per petició

    while True:
        resposta = requests.get(f"{URL}/viatgers", params={"skip": skip, "limit": limit})
        pagina = resposta.json()["resultats"]

        if len(pagina) == 0:  # pàgina buida = ja no queden més registres
            break

        tots.extend(pagina)  # afegim els viatgers d'aquesta pàgina a la llista
        skip += limit  # la propera petició comença 100 registres més endavant

    return pd.DataFrame(tots)  # convertim la llista de diccionaris en una taula


# Prova POST, GET, PUT, PATCH i DELETE (amb respostes correctes i d'error)
def provar_crud():
    nou = {
        "classe": 2,
        "supervivent": 1,
        "nom": "Prova, Sra. Maria",
        "sexe": "dona",
        "edat": 28,
        "tarifa": 30.5,
        "port": "C",
    }

    # POST amb dades correctes -> 201 (Created)
    resposta = requests.post(f"{URL}/viatgers", json=nou)
    print("POST correcte:", resposta.status_code)
    id_nou = resposta.json()["id"]  # guardem l'id per als passos següents

    # POST amb dades incorrectes (classe 7, i només hi ha 1, 2 i 3) -> 422
    nou_dolent = {**nou, "classe": 7}
    resposta = requests.post(f"{URL}/viatgers", json=nou_dolent)
    print("POST incorrecte:", resposta.status_code)

    # GET del viatger nou, per comprovar que existeix -> 200
    resposta = requests.get(f"{URL}/viatgers/{id_nou}")
    print("GET del nou viatger:", resposta.status_code)

    # PUT: substituïm totes les dades (enviem tots els camps) -> 200
    canvi_complet = {**nou, "nom": "Prova, Sra. Maria (PUT)", "edat": 40}
    resposta = requests.put(f"{URL}/viatgers/{id_nou}", json=canvi_complet)
    print("PUT:", resposta.status_code, "-> edat:", resposta.json()["edat"])

    # PATCH: canviem només l'edat (enviem un sol camp) -> 200
    resposta = requests.patch(f"{URL}/viatgers/{id_nou}", json={"edat": 30})
    print("PATCH:", resposta.status_code, "-> edat:", resposta.json()["edat"])

    # DELETE -> 200
    resposta = requests.delete(f"{URL}/viatgers/{id_nou}")
    print("DELETE:", resposta.status_code)

    # Tornem a esborrar el mateix: ja no existeix -> 404
    resposta = requests.delete(f"{URL}/viatgers/{id_nou}")
    print("DELETE repetit:", resposta.status_code)


# ---------- PROGRAMA PRINCIPAL ---------
# Si el servidor no respon, aturem el programa
if not comprovar_connexio():
    exit()

# 1. Descarreguem les dades amb paginació
df = descarregar_viatgers()
print("Registres descarregats:", len(df))

# 2. Netegem els valors nuls
print("Nuls abans de netejar:")
print(df.isna().sum())
df["edat"] = df["edat"].fillna(df["edat"].median())  # omplim les edats buides amb la mediana
df["tarifa"] = df["tarifa"].fillna(df["tarifa"].median())  # el mateix amb la tarifa
df = df.dropna(subset=["port"])  # esborrem les poques files sense port d'embarcament

# 3. Agrupació: % de supervivència per classe i sexe
# groupby agrupa, mean() fa la mitjana de 0/1 (= proporció de supervivents),
# unstack() converteix el sexe en columnes i "* 100" ho passa a percentatge
supervivencia = df.groupby(["classe", "sexe"])["supervivent"].mean().unstack() * 100
print("\nSupervivència (%) per classe i sexe:")
print(supervivencia.round(1))

# 4. Proves de crear, modificar i eliminar
print("\nProves CRUD:")
provar_crud()

# 5. Gràfics: un panell amb dos gràfics un al costat de l'altre
fig, (graf1, graf2) = plt.subplots(1, 2, figsize=(13, 5))

# Gràfic 1: barres agrupades
supervivencia.plot(kind="bar", ax=graf1, rot=0)
graf1.set_title("Supervivència per classe i sexe")
graf1.set_xlabel("Classe")
graf1.set_ylabel("Supervivència (%)")
graf1.legend(title="Sexe")

# Gràfic 2: boxplot de l'edat per classe (una caixa per cada classe)
edats = [df[df["classe"] == c]["edat"] for c in [1, 2, 3]]
caixes = graf2.boxplot(edats, medianprops={"color": "red"})
graf2.set_xticklabels(["1a", "2a", "3a"])
graf2.set_title("Edat dels viatgers per classe")
graf2.set_xlabel("Classe")
graf2.set_ylabel("Edat (anys)")
graf2.legend([caixes["medians"][0]], ["Mediana"])  # llegenda: la ratlla vermella és la mediana

# 6. Guardem el panell com a imatge i el mostrem
plt.tight_layout()
plt.savefig("panell.png")
print("\nImatge guardada: panell.png")
plt.show()