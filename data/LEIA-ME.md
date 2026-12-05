# Dados de referência a carregar

## Municípios (`municipios.csv`)

A AgroIntel **não inventa** a lista de municípios. O ficheiro `municipios.csv` está vazio de propósito (só tem o cabeçalho) até o Diano fornecer a lista oficial, conforme a Lei da Divisão Político-Administrativa em vigor.

Formato (UTF-8, separador vírgula):

```csv
province_code,name
huambo,Bailundo
```

- `province_code` é o código da província usado na plataforma (ver `apps/geo/domain/catalog.py`, por exemplo `huambo`, `cuanza-sul`, `icolo-e-bengo`).
- `name` é o nome oficial do município, com acentos.

Carregar (pode correr-se várias vezes; não cria duplicados):

```powershell
python manage.py load_municipalities data/municipios.csv
```

Se alguma linha tiver um código de província desconhecido, o comando pára e não carrega nada (PRD-02.4).
