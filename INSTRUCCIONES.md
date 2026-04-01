# INSTRUCCIONES COMPLETAS — ratecurves

Todo lo que tienes que hacer, comando por comando.

---

## REQUISITOS PREVIOS

Necesitas tener instalado:
- **Git** — https://git-scm.com/downloads
- **Python 3.9+** — `python --version`
- **pip** — `pip --version`
- **Cuenta de GitHub** — https://github.com
- **Cuenta de PyPI** — https://pypi.org/account/register/ (créala si no la tienes)

---

## PASO 1 — Descarga esta carpeta

Descarga la carpeta completa `ratecurves/` que te estoy compartiendo.
Ábrela en tu editor de código (VS Code, etc).

---

## PASO 2 — Reemplazar placeholders con tus datos

Usa "buscar y reemplazar" global en tu editor (en VS Code: `Ctrl+Shift+H`).

### Reemplazo 1: tu usuario de GitHub

```
Buscar:    DGallardoL
Reemplazar: tu-usuario-real-de-github
```

Esto aparece en: `README.md`, `pyproject.toml`, `notebooks/tutorial.ipynb`

### Reemplazo 2: tu nombre

```
Buscar:    Damian Gallardo
Reemplazar: Tu Nombre Real
```

Esto aparece en: `pyproject.toml`, `LICENSE`, `Dockerfile`

### Reemplazo 3: tu email

```
Buscar:    damiangallardoloya@gmail.com
Reemplazar: damiangallardoloya@gmail.com
```

Esto aparece en: `pyproject.toml`, `Dockerfile`

### Reemplazo 4: el año (si quieres)

En `LICENSE`, la línea dice `Copyright (c) 2025 Tu Nombre`.
Cámbialo al año actual si aplica.

---

## PASO 3 — Crear el repo en GitHub

1. Ve a **https://github.com/new**
2. Llena así:
   - **Repository name**: `ratecurves`
   - **Description**: (copia y pega exactamente esto):
     ```
     Python library for yield curve construction, bond pricing, and fixed-income risk analytics. Bootstrapping, Nelson-Siegel/Svensson models, duration/convexity/DV01, key rate durations, Z-spread, and live US Treasury data from FRED.
     ```
   - Selecciona **Public**
   - ❌ NO marques "Add a README file"
   - ❌ NO marques "Add .gitignore"
   - ❌ NO selecciones License (ya la tienes)
3. Click **Create repository**
4. GitHub te mostrará una pantalla con instrucciones — ignóralas, usa las de abajo.

---

## PASO 4 — Subir el código a GitHub

Abre una terminal, navega a la carpeta del proyecto y ejecuta estos comandos **uno por uno**:

```bash
# 1. Entra a la carpeta del proyecto
cd ratecurves

# 2. Inicializa git
git init

# 3. Agrega todos los archivos
git add .

# 4. Primer commit
git commit -m "Initial commit: ratecurves v0.1.0 — yield curve & fixed income analytics"

# 5. Conecta con tu repo de GitHub (CAMBIA tu-usuario)
git remote add origin https://github.com/tu-usuario/ratecurves.git

# 6. Renombra la rama a main
git branch -M main

# 7. Push
git push -u origin main
```

### Verifica que subió bien:
- Abre `https://github.com/tu-usuario/ratecurves` en tu navegador
- Deberías ver el README con los badges renderizados
- El badge "Open in Colab" debería ser clickeable

### Agrega topics al repo (opcional pero recomendado):
1. En la página del repo, a la derecha hay un engranaje ⚙️ junto a "About"
2. Clickéalo y agrega estos topics:
   ```
   python, yield-curve, fixed-income, bonds, finance, quantitative-finance,
   nelson-siegel, duration, convexity, treasury, fred, bootstrapping
   ```

---

## PASO 5 — Publicar en PyPI

### 5.1 Crear un API token en PyPI

1. Ve a https://pypi.org/manage/account/token/
2. Token name: `ratecurves-upload`
3. Scope: "Entire account" (para la primera vez)
4. Click **Create token**
5. **COPIA EL TOKEN** — empieza con `pypi-` — lo necesitas en el siguiente paso
   (Solo lo puedes ver UNA vez)

### 5.2 Construir y subir el paquete

En tu terminal, dentro de la carpeta del proyecto:

```bash
# 1. Instala las herramientas de build
pip install build twine

# 2. Construye el paquete
python -m build

# 3. Verifica que el paquete está bien
twine check dist/*
# Debe decir "PASSED" para ambos archivos

# 4. Sube a PyPI
twine upload dist/*
```

Cuando `twine upload` te pida credenciales:
```
Enter your username: __token__
Enter your password: pypi-TU-TOKEN-COMPLETO-AQUI
```

**IMPORTANTE**: el username es literalmente `__token__` (con los guiones bajos).

### 5.3 Verifica que se publicó

Espera ~2 minutos, luego:

```bash
pip install ratecurves
python -c "import ratecurves; print(ratecurves.__version__)"
```

Debe imprimir: `0.1.0`

También puedes verificar en: `https://pypi.org/project/ratecurves/`

---

## PASO 6 — Verificar el notebook en Google Colab

1. Abre este link (cambiando tu-usuario):
   ```
   https://colab.research.google.com/github/tu-usuario/ratecurves/blob/main/notebooks/tutorial.ipynb
   ```
2. En Colab, haz **Runtime → Run all**
3. La primera celda instala `ratecurves` desde PyPI
4. Todas las celdas deben correr sin error
5. La sección 6 (FRED data) necesita internet — Colab lo tiene

---

## PASO 7 — Verificar que CI pasa (automático)

Cuando hiciste push en el paso 4, GitHub Actions empezó a correr automáticamente.

1. Ve a `https://github.com/tu-usuario/ratecurves/actions`
2. Deberías ver el workflow "CI" corriendo o ya completado
3. Si está en verde ✅, todo bien
4. Si falla, revisa qué test falló (probablemente un tema de versión de Python)

---

## PASO 8 — Docker (solo si te lo piden o quieres verificar)

Si tienes Docker instalado:

```bash
cd ratecurves

# Correr los 45 tests dentro del container
docker compose run test

# Correr la demo
docker compose run demo

# Correr el análisis de bonos
docker compose run bond-analysis

# Shell interactivo con la librería cargada
docker compose run shell
```

---

## QUÉ ENTREGAR EN CANVAS

| Entregable | Qué poner |
|---|---|
| Link al repo | `https://github.com/tu-usuario/ratecurves` |
| Link al README | `https://github.com/tu-usuario/ratecurves#readme` |
| Link a Colab | Ya está DENTRO del README como badge clickeable |

---

## ESTRUCTURA DE ARCHIVOS QUE ESTÁS SUBIENDO

```
ratecurves/
├── .github/
│   └── workflows/
│       ├── ci.yml              ← Tests automáticos (Python 3.9-3.12)
│       └── publish.yml         ← Auto-publish a PyPI en GitHub Release
├── .gitignore
├── Dockerfile                  ← Imagen Docker
├── docker-compose.yml          ← 5 servicios: test, demo, bond-analysis, model-fitting, shell
├── LICENSE                     ← MIT
├── MANIFEST.in
├── README.md                   ← Documentación principal + badge Colab
├── pyproject.toml              ← Configuración del paquete pip
├── setup.py                    ← Compatibilidad backwards
│
├── ratecurves/                 ← CÓDIGO DE LA LIBRERÍA
│   ├── __init__.py             ← API pública, version
│   ├── curve.py                ← YieldCurve, bootstrapping, interpolación
│   ├── models.py               ← Nelson-Siegel, Svensson, fitting
│   ├── bond.py                 ← Bond pricing, YTM, Z-spread, portfolio
│   ├── risk.py                 ← Duration, convexity, DV01, key rate durations
│   ├── data.py                 ← Fetch de datos de FRED (gratis, sin API key)
│   └── plot.py                 ← Visualización
│
├── tests/                      ← 45 TESTS (todos pasan)
│   ├── __init__.py
│   ├── test_curve.py           ← 18 tests
│   ├── test_bond.py            ← 17 tests
│   └── test_models.py          ← 10 tests
│
├── examples/                   ← 3 SCRIPTS EJECUTABLES
│   ├── quick_start.py
│   ├── bond_analysis.py
│   └── model_fitting.py
│
└── notebooks/
    └── tutorial.ipynb          ← NOTEBOOK TUTORIAL PARA COLAB
```

---

## SI ALGO FALLA

### "Permission denied" al hacer push
```bash
# Configura tu identidad de git si no lo has hecho
git config --global user.name "Tu Nombre"
git config --global user.email "tu@email.com"
```
Si usas 2FA en GitHub, necesitas un Personal Access Token:
GitHub → Settings → Developer settings → Personal access tokens → Generate

### "twine upload" da error 403
- Verifica que el username sea exactamente `__token__`
- Verifica que el password sea el token completo (empieza con `pypi-`)
- Si el nombre ya está tomado, cámbialo en `pyproject.toml` campo `name`

### GitHub Actions CI falla
- Ve a la pestaña Actions, click en el workflow fallido
- Revisa qué test falló y en qué versión de Python
- Los tests los probé en Python 3.12 y todos pasan

### El badge de Colab no funciona
- El repo DEBE ser público
- Verifica que reemplazaste `DGallardoL` en `notebooks/tutorial.ipynb`
- El path debe ser exacto: `notebooks/tutorial.ipynb`

### `pip install ratecurves` no encuentra el paquete
- Espera 2-5 minutos después de hacer `twine upload`
- PyPI tarda un poco en indexar paquetes nuevos
