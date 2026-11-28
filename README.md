# Activitat FastAPI: CRUD de viatgers del Titanic

API feta amb FastAPI per consultar i gestionar els viatgers del Titanic, i un client en Python que la consumeix, analitza les dades amb pandas i genera gràfics amb matplotlib.

## Estructura

```
activitat-titanic/
├── datasets/titanic3.csv   # dades
├── main.py                 # servidor (FastAPI)
├── client.py               # client (requests, pandas, matplotlib)
├── pyproject.toml
└── uv.lock
```

## Com executar-ho

Cal tenir [uv](https://docs.astral.sh/uv/) instal·lat.

```powershell
uv sync
```

Terminal 1, el servidor:

```powershell
uv run fastapi dev main.py
```

La documentació interactiva és a http://127.0.0.1:8000/docs

Terminal 2, el client (amb el servidor en marxa):

```powershell
uv run client.py
```

El client genera la imatge `panell.png` amb els gràfics.

## Explicació de main.py

El `main.py` és el servidor, fet amb FastAPI. Primer carrego el dataset del Titanic amb pandas: són 1309 registres, i m'he quedat amb 7 columnes que he passat al català. També he afegit una columna `id` fixa, que no canvia encara que esborri viatgers. Com que JSON no admet valors buits (`NaN`), els canvio per `None`, i després passo el dataset a una llista de diccionaris. L'API treballa amb aquesta llista.

Per validar les dades que arriben he fet servir Pydantic. El model `ViatgerNou` defineix els camps, el tipus i les restriccions: per exemple, la classe ha de ser entre 1 i 3 i el sexe només pot ser `home` o `dona`. Si les dades no ho compleixen, FastAPI respon amb un error 422 automàticament. Per al PATCH he fet un segon model, `ViatgerModificat`, on tots els camps són opcionals.

| Mètode | Ruta | Què fa |
|---|---|---|
| GET | `/` | Missatge de benvinguda, total de registres i enllaç a `/docs` |
| GET | `/viatgers` | Llista amb filtres (classe, supervivent, sexe, cerca per nom) i paginació (`skip`, `limit`) |
| GET | `/viatgers/{id}` | Retorna un viatger pel seu id (404 si no existeix) |
| POST | `/viatgers` | Crea un viatger nou (201) |
| PUT | `/viatgers/{id}` | Substitueix totes les dades del viatger |
| PATCH | `/viatgers/{id}` | Modifica només els camps enviats |
| DELETE | `/viatgers/{id}` | Elimina un viatger (404 si no existeix) |

La funció `buscar_viatger` busca per id i llança un error 404 si no existeix. La fan servir el GET de detall, el PUT, el PATCH i el DELETE, així no es repeteix codi.

## Explicació de client.py

El `client.py` és un programa independent que es connecta a l'API amb `requests`. Primer comprova que el servidor està engegat. Després descarrega tots els viatgers amb paginació automàtica: demana pàgines de 100 registres, augmentant `skip` cada vegada, fins que n'arriba una de buida. Amb les dades es crea un DataFrame de pandas.

Es netegen els valors nuls: s'omple l'edat i la tarifa amb la mediana, i s'eliminen les poques files sense port d'embarcament. Després s'agrupa per classe i sexe per calcular el percentatge de supervivència.

També es prova el CRUD: es crea un viatger amb POST, es fa una prova amb dades incorrectes que dona un 422, es modifica amb PUT i PATCH, s'esborra amb DELETE, i es torna a esborrar per comprovar el 404.

Finalment es genera un panell amb dos gràfics amb matplotlib: barres de supervivència per classe i sexe, i un boxplot de l'edat per classe, amb la mediana a la llegenda. El panell es guarda com a `panell.png`.
