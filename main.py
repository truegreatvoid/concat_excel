from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import pandas as pd
from io import BytesIO
import secrets
import re

app = FastAPI()

app.mount('/static', StaticFiles(directory='static'), name='static')
templates = Jinja2Templates(directory='templates')

SESSIONS: dict[str, dict] = {}

def _df_to_html(df: pd.DataFrame, title: str) -> str:
    max_rows = 5
    df_preview = df.head(max_rows)
    html_table = df_preview.to_html(index=False, border=0, classes='preview-table')
    return (
        '<div class=\"card\">'
        f'<div class=\"card-header\">{title} (mostrando até {max_rows} linhas)</div>'
        '<div class=\"card-body\">'
        f'<div class=\"table-wrapper\">{html_table}</div>'
        '</div></div>'
    )

def _excel_to_html(content: bytes, label: str) -> str:
    try:
        df = pd.read_excel(BytesIO(content), sheet_name=0, engine='openpyxl')
        return _df_to_html(df, label)
    except Exception as exc:
        return (
            '<div class=\"card error\">'
            f'<div class=\"card-header\">Erro ao ler {label}</div>'
            f'<div class=\"card-body\"><pre>{str(exc)}</pre></div>'
            '</div>'
        )

@app.get('/', response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse('index.html', {'request': request})

@app.post('/preview', response_class=HTMLResponse)
async def preview(request: Request, file_a: UploadFile | None = File(None), file_b: UploadFile | None = File(None)):
    table_a_html = None
    table_b_html = None

    if file_a is not None and file_a.filename:
        content_a = await file_a.read()
        table_a_html = _excel_to_html(content_a, f'Arquivo A: {file_a.filename}')
    if file_b is not None and file_b.filename:
        content_b = await file_b.read()
        table_b_html = _excel_to_html(content_b, f'Arquivo B: {file_b.filename}')

    return templates.TemplateResponse(
        '_preview.html',
        {'request': request, 'table_a_html': table_a_html, 'table_b_html': table_b_html},
    )

def _read_excel_df(content: bytes) -> pd.DataFrame:
    return pd.read_excel(BytesIO(content), sheet_name=0, engine='openpyxl')

def _read_all_sheets(content: bytes) -> dict[str, pd.DataFrame]:
    return pd.read_excel(BytesIO(content), sheet_name=None, engine='openpyxl')

def _slugify(value: str) -> str:
    value = str(value).strip()
    value = re.sub(r'[\\/:*?\\[\\]]', '-', value)
    value = re.sub(r'\\s+', ' ', value)
    return value[:200]

def _safe_sheet_name(name: str) -> str:
    name = re.sub(r'[:\\\\/?*\\[\\]]', '-', name)
    name = name.strip()
    if len(name) == 0:
        name = 'Sheet'
    return name[:200]

@app.post('/start', response_class=HTMLResponse)
async def start(
    request: Request,
    file_a: UploadFile | None = File(None),
    file_b: UploadFile | None = File(None),
):
    if file_a is None or not file_a.filename:
        return templates.TemplateResponse(
            '_wizard_error.html',
            {'request': request, 'message': 'Envie a primeira planilha (Arquivo A) para continuar.'},
        )

    content_a = await file_a.read()
    try:
        df_a = _read_excel_df(content_a)
    except Exception as exc:
        return templates.TemplateResponse(
            '_wizard_error.html',
            {'request': request, 'message': f'Não foi possível ler o Arquivo A: {exc}'},
        )

    session_id = secrets.token_urlsafe(16)
    sess: dict = {'df_a': df_a, 'file_b_sheets': None, 'columns': list(df_a.columns)}
    base_loaded = False

    if file_b is not None and file_b.filename:
        try:
            content_b = await file_b.read()
            sheets = _read_all_sheets(content_b)
            sheets = {k: v.copy() for k, v in sheets.items()}
            sess['file_b_sheets'] = sheets
            base_loaded = True
        except Exception as exc:
            return templates.TemplateResponse(
                '_wizard_error.html',
                {'request': request, 'message': f'Não foi possível ler o Arquivo B: {exc}'},
            )

    SESSIONS[session_id] = sess

    return templates.TemplateResponse(
        'step_config.html',
        {'request': request, 'session_id': session_id, 'columns': sess['columns'], 'base_loaded': base_loaded},
    )

@app.post('/ref-values', response_class=HTMLResponse)
async def ref_values(
    request: Request,
    session_id: str = Form(...),
    ref_col: str = Form(...),
):
    sess = SESSIONS.get(session_id)
    if not sess:
        return templates.TemplateResponse('_wizard_error.html', {'request': request, 'message': 'Sessão expirada.'})
    df_a: pd.DataFrame = sess['df_a']

    if ref_col not in df_a.columns:
        return templates.TemplateResponse('_wizard_error.html', {'request': request, 'message': 'Coluna inválida.'})

    values = (
        df_a[ref_col]
        .dropna()
        .astype(str)
        .map(str.strip)
        .replace('', pd.NA)
        .dropna()
        .unique()
        .tolist()
    )
    values = sorted(values, key=lambda x: (x is None, str(x).lower()))

    return templates.TemplateResponse('_ref_values.html', {'request': request, 'session_id': session_id, 'ref_col': ref_col, 'values': values})

def _sort_df(df: pd.DataFrame) -> pd.DataFrame:
    cols = list(df.columns)
    if 'Data Hora' in cols:
        try:
            s = pd.to_datetime(df['Data Hora'], errors='coerce', dayfirst=True)
            return df.assign(_ord=s).sort_values('_ord').drop(columns=['_ord'])
        except Exception:
            return df
    if 'Data' in cols and 'Hora' in cols:
        try:
            s = pd.to_datetime(df['Data'].astype(str) + ' ' + df['Hora'].astype(str), errors='coerce', dayfirst=True)
            return df.assign(_ord=s).sort_values('_ord').drop(columns=['_ord'])
        except Exception:
            return df
    return df

@app.post('/generate')
async def generate(
    session_id: str = Form(...),
    ref_col: str = Form(...),
    ref_value: str = Form(...),
    sep: str = Form('-'),
    key_cols: list[str] = Form(...),
):
    sess = SESSIONS.get(session_id)
    if not sess:
        return StreamingResponse(BytesIO(b'Sessao expirada'), media_type='text/plain', status_code=400)

    df_a: pd.DataFrame = sess['df_a'].copy()
    file_b_sheets: dict | None = sess.get('file_b_sheets')

    if ref_col not in df_a.columns:
        return StreamingResponse(BytesIO(b'Coluna de referencia invalida'), media_type='text/plain', status_code=400)
    for c in key_cols:
        if c not in df_a.columns:
            return StreamingResponse(BytesIO(b'Coluna de chave invalida'), media_type='text/plain', status_code=400)

    df_a[ref_col] = df_a[ref_col].astype(str).str.strip()
    filtered = df_a[df_a[ref_col] == str(ref_value).strip()].copy()

    if filtered.empty:
        return StreamingResponse(BytesIO(b'Nenhuma linha encontrada para o filtro selecionado.'), media_type='text/plain', status_code=400)

    for c in key_cols:
        filtered[c] = filtered[c].astype(str).str.strip()
    filtered['_key'] = filtered[key_cols].agg(lambda r: f'{sep}'.join([str(x) for x in r.values]), axis=1)

    grouped = {k: v.drop(columns=['_key']).copy() for k, v in filtered.groupby('_key')}

    if file_b_sheets is None:
        file_b_sheets = {}

    result_sheets: dict[str, pd.DataFrame] = {}
    for sheet_name, df in file_b_sheets.items():
        result_sheets[sheet_name] = df.copy()

    for key, df_key in grouped.items():
        df_key = _sort_df(df_key)
        sheet_name = _safe_sheet_name(key)
        if sheet_name in result_sheets:
            old = result_sheets[sheet_name]
            new_df = pd.concat([old, df_key], ignore_index=True)
            result_sheets[sheet_name] = new_df
        else:
            result_sheets[sheet_name] = df_key

    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        seen: set[str] = set()
        for key, df_sheet in result_sheets.items():
            base = _safe_sheet_name(key)
            name = base
            i = 1
            while name in seen:
                suffix = f'_{i}'
                name = (base[: 31 - len(suffix)]) + suffix
                i += 1
            seen.add(name)
            df_sheet.to_excel(writer, sheet_name=name, index=False)

    output.seek(0)
    fname = f"base_{_slugify(ref_col)}_{_slugify(ref_value)}.xlsx"
    headers = {'Content-Disposition': f'attachment; filename=\"{fname}\"'}
    return StreamingResponse(output, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers=headers)
