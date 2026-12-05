"""Treino do classificador de pragas da AgroIntel (ADR-014). Para correr no Google Colab.

Transferência de aprendizagem com MobileNetV3Small (por omissão) ou EfficientNetB0, a partir
de pesos ImageNet. Exporta:
  - <saida>/modelo.keras  (modelo Keras completo)
  - <saida>/modelo.tflite (para a app, diagnóstico offline)
  - <saida>/modelo.onnx   (para o serviço de IA, `MODEL_PATH`)
  - <saida>/labels.txt    (um código de praga por linha, pela ordem das saídas)

Entrada do modelo: RGB 224 × 224, float32 em 0–255 (o pré-processamento está dentro do modelo).

Este script NÃO declara métricas de produção. O relatório de validação é só informativo: um modelo
só entra em produção se superar o atual no conjunto de validação angolano (AG-04 §1 e §4).

Uso:
    python train_classifier.py --dados /content/dataset --saida /content/modelo --arquitetura mobilenetv3
"""

import argparse
import json
from pathlib import Path

IMG_SIZE = 224


def build_model(num_classes: int, architecture: str):
    import tensorflow as tf

    inputs = tf.keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3), name="input")
    augment = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.1),
            tf.keras.layers.RandomZoom(0.1),
        ],
        name="aumento",
    )
    if architecture == "efficientnetb0":
        base = tf.keras.applications.EfficientNetB0(include_top=False, weights="imagenet", pooling="avg")
    else:
        base = tf.keras.applications.MobileNetV3Small(
            include_top=False, weights="imagenet", pooling="avg", include_preprocessing=True
        )
    base.trainable = False
    x = base(augment(inputs), training=False)
    x = tf.keras.layers.Dropout(0.2)(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="probabilidades")(x)
    return tf.keras.Model(inputs, outputs), base


def load_datasets(data_dir: Path, batch_size: int):
    import tensorflow as tf

    common = {"image_size": (IMG_SIZE, IMG_SIZE), "batch_size": batch_size, "label_mode": "categorical"}
    train = tf.keras.utils.image_dataset_from_directory(data_dir / "treino", shuffle=True, seed=42, **common)
    val = tf.keras.utils.image_dataset_from_directory(data_dir / "validacao", shuffle=False, **common)
    return train, val


def export(model, labels: list[str], out: Path) -> None:
    import tensorflow as tf

    out.mkdir(parents=True, exist_ok=True)
    model.save(out / "modelo.keras")
    (out / "labels.txt").write_text("\n".join(labels) + "\n", encoding="utf-8")

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]  # quantização dinâmica: app mais pequena
    (out / "modelo.tflite").write_bytes(converter.convert())

    import tf2onnx

    spec = (tf.TensorSpec((None, IMG_SIZE, IMG_SIZE, 3), tf.float32, name="input"),)
    tf2onnx.convert.from_keras(model, input_signature=spec, opset=17, output_path=str(out / "modelo.onnx"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--dados", type=Path, required=True, help="Pasta com treino/ e validacao/ (uma subpasta por praga)"
    )
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--arquitetura", choices=["mobilenetv3", "efficientnetb0"], default="mobilenetv3")
    parser.add_argument("--epocas", type=int, default=10)
    parser.add_argument("--epocas-afinacao", type=int, default=5)
    parser.add_argument("--lote", type=int, default=32)
    args = parser.parse_args()

    import tensorflow as tf

    train, val = load_datasets(args.dados, args.lote)
    labels = list(train.class_names)
    model, base = build_model(len(labels), args.arquitetura)
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=args.epocas)

    # Afinação: descongela as últimas camadas da base com taxa de aprendizagem baixa.
    base.trainable = True
    for layer in base.layers[:-30]:
        layer.trainable = False
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-5), loss="categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=args.epocas_afinacao)

    export(model, labels, args.saida)
    report = model.evaluate(val, return_dict=True)
    (args.saida / "relatorio-validacao.json").write_text(
        json.dumps(
            {
                "arquitetura": args.arquitetura,
                "classes": labels,
                "validacao": report,
                "nota": "Informativo. Não é métrica de produção (AG-04 §4).",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Exportado para {args.saida}")


if __name__ == "__main__":
    main()
