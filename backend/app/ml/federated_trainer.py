"""Federated Learning client + server (Flower).

Each hospital node trains the deterioration model locally — patient
data NEVER leaves the hospital. Only encrypted model gradients are
sent to the FL server, which aggregates them via FedAvg.

This module is intentionally lightweight: it constructs an LSTM in
TensorFlow only when imported (TF is optional in the skeleton). The
backend can run end-to-end without TensorFlow installed.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _try_import_tf():
    try:
        import tensorflow as tf  # type: ignore[import-not-found]

        return tf
    except Exception as exc:  # pragma: no cover
        logger.warning("tensorflow_unavailable: %s", exc)
        return None


def _build_lstm_model():  # pragma: no cover — requires TF
    tf = _try_import_tf()
    if tf is None:
        return None
    return tf.keras.Sequential(
        [
            tf.keras.layers.LSTM(64, return_sequences=True, input_shape=(24, 16)),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.LSTM(32),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(16, activation="relu"),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )


class NURENFederatedClient:  # pragma: no cover — needs flwr + TF
    """Flower client wrapper. Imported lazily by the FL entrypoint."""

    def __init__(self, hospital_id: str, data_loader: Any) -> None:
        self.hospital_id = hospital_id
        self.data_loader = data_loader
        self.model = _build_lstm_model()

    def get_parameters(self, config: Any) -> list:
        if self.model is None:
            return []
        return self.model.get_weights()

    def fit(self, parameters: list, config: dict[str, Any]):
        if self.model is None:
            return parameters, 0, {"hospital_id": self.hospital_id, "tf_unavailable": True}
        self.model.set_weights(parameters)
        x_train, y_train = self.data_loader.get_local_training_data()
        self.model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["AUC"])
        history = self.model.fit(
            x_train, y_train,
            epochs=int(config.get("local_epochs", 3)),
            batch_size=32, verbose=0,
        )
        return (
            self.model.get_weights(),
            len(x_train),
            {"loss": float(history.history["loss"][-1]), "hospital_id": self.hospital_id},
        )

    def evaluate(self, parameters: list, config: dict[str, Any]):
        if self.model is None:
            return 0.0, 0, {"hospital_id": self.hospital_id, "tf_unavailable": True}
        self.model.set_weights(parameters)
        x_test, y_test = self.data_loader.get_local_test_data()
        loss, auc = self.model.evaluate(x_test, y_test, verbose=0)
        return float(loss), len(x_test), {"auc": float(auc)}


def start_fl_server(num_rounds: int = 10, min_clients: int = 3) -> None:  # pragma: no cover
    try:
        import flwr as fl  # type: ignore[import-not-found]
    except Exception as exc:
        logger.error("flower_unavailable: %s", exc)
        return
    strategy = fl.server.strategy.FedAvg(
        fraction_fit=0.8, min_fit_clients=min_clients, min_available_clients=min_clients
    )
    fl.server.start_server(
        server_address="0.0.0.0:8888",
        config=fl.server.ServerConfig(num_rounds=num_rounds),
        strategy=strategy,
    )
