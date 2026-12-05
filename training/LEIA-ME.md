# Treino do modelo de diagnóstico (Google Colab)

O treino **não corre** no PC de desenvolvimento nem no CI. Corre no Google Colab com GPU, a partir de `AgroIntel_Treino_Colab.ipynb` e `train_classifier.py` (ADR-014). Nenhuma métrica é declarada aqui: um modelo só entra em produção se superar o atual no conjunto de validação angolano (AG-04 §1 e §4).

## Estrutura do conjunto de dados

Uma subpasta por classe, com o **código do catálogo de pragas** como nome (o mesmo que o Django usa):

```
agrointel-dataset/
├── treino/
│   ├── lagarta-do-cartucho/   *.jpg
│   ├── tuta-absoluta/         *.jpg
│   ├── mosca-da-fruta/        *.jpg
│   ├── ferrugem-do-feijao/    *.jpg
│   ├── mildio-do-tomateiro/   *.jpg
│   └── saudavel/              *.jpg
└── validacao/                 (mesmas subpastas; fotografias angolanas validadas por técnico)
```

- Pré-treino com conjuntos públicos (ex.: PlantVillage) e fotografias reais recolhidas por agentes, só com aceitação dos termos pelo produtor (AG-04 §5).
- A pasta `validacao/` deve ter fotografias angolanas que **não** estejam em `treino/`.

## Passos no Colab

1. Abrir `AgroIntel_Treino_Colab.ipynb` no Colab e escolher GPU (**Ambiente de execução → Alterar tipo**).
2. Pôr o conjunto de dados no Google Drive (`MyDrive/agrointel-dataset`).
3. Carregar `train_classifier.py` para o Colab e correr as células por ordem.
4. Descarregar da pasta de saída: `modelo.onnx` e `labels.txt` (serviço de IA), `modelo.tflite` (app) e `relatorio-validacao.json`.

## Pôr o modelo no serviço

Copiar `modelo.onnx` e `labels.txt` para a pasta montada no contentor `ai` e definir `MODEL_PATH=/models/modelo.onnx` e `MODEL_VERSION` (ex.: `mnv3-2027-03`). Ver `services/ai/LEIA-ME.md`.
