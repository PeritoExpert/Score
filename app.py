import os
import re
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from placapi import (
    PlacApi,
    PlacApiError,
    InsufficientCreditsError,
    NotFoundError,
    AuthError,
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "legalper_dev")

api_key = os.getenv("PLACAPI_API_KEY")
placapi = PlacApi(api_key)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/consultar", methods=["POST"])
def consultar():
    data = request.get_json() or {}
    placa = (data.get("placa") or "").strip().upper()
    doc_type = (data.get("docType") or "CC").strip().upper()
    doc_number = (data.get("docNumber") or "").strip()

    # Limpiar el documento: quitar puntos, guiones y espacios
    doc_number = re.sub(r"[^0-9A-Za-z]", "", doc_number)

    # Si es NIT, quitar el dígito de verificación (dejar solo los primeros 9 dígitos)
    if doc_type == "NIT" and len(doc_number) > 9:
        doc_number = doc_number[:9]

    if not placa or not doc_number:
        return jsonify({
            "ok": False,
            "error": "La placa y el número de documento son obligatorios."
        }), 400

    try:
        resultado = placapi.consulta_full(placa, doc_type, doc_number)
        return jsonify({"ok": True, "data": resultado})

    except NotFoundError:
        if doc_type == "NIT":
            msg = (
                "El NIT no coincide con un propietario activo de esa placa. "
                "Verifica que sean los 9 dígitos sin dígito de verificación."
            )
        else:
            msg = (
                f"El documento ({doc_type}) no coincide con un propietario activo de esa placa. "
                "Verifica el tipo de documento (CC, CE, NIT, TI, PA, etc.) o prueba con el dueño actual."
            )
        return jsonify({"ok": False, "error": msg}), 404

    except InsufficientCreditsError:
        return jsonify({
            "ok": False,
            "error": "No tienes créditos suficientes en PlacApi para esta consulta."
        }), 402

    except AuthError:
        return jsonify({
            "ok": False,
            "error": "La API Key de PlacApi es inválida. Revisa tu archivo .env."
        }), 401

    except PlacApiError as e:
        return jsonify({
            "ok": False,
            "error": f"Error de PlacApi: {getattr(e, 'message', str(e))}"
        }), 500

    except Exception as e:
        return jsonify({
            "ok": False,
            "error": f"Error inesperado en el servidor: {str(e)}"
        }), 500


@app.route("/informe")
def informe():
    return render_template("informe.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=False)
