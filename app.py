from flask import Flask, render_template
from pymongo import MongoClient

app = Flask(__name__)

# --- CONFIGURACIÓN DE MONGODB ---
# Asegúrate de que tu base de datos se llame 'Escuela' y la colección 'Calificaciones'
# O ajusta estos nombres según tu entorno local.
client = MongoClient('mongodb://localhost:27017/')
db = client['Escuela']
collection = db['Calificaciones']

@app.route('/')
def dashboard():
    # --- PIPELINE 1: Promedios por Carrera ---
    pipeline_carreras = [
        {
            "$group": {
                "_id": "$CARRERA",
                "Promedio_Parcial1": { "$avg": "$ACTAS.CALIF 1° PARC" },
                "Promedio_Parcial2": { "$avg": "$ACTAS.CALIF 2° PARC" },
                "Promedio_Parcial3": { "$avg": "$ACTAS.CALIF 3° PARC" }
            }
        },
        {
            "$project": {
                "Carrera": "$_id",
                "P1": { "$round": ["$Promedio_Parcial1", 2] },
                "P2": { "$round": ["$Promedio_Parcial2", 2] },
                "P3": { "$round": ["$Promedio_Parcial3", 2] },
                "_id": 0
            }
        }
    ]
    data_carreras = list(collection.aggregate(pipeline_carreras))

    # --- PIPELINE 2: Alumnos Reprobados (>2 Parciales) por Materia ---
    pipeline_reprobados = [
        {
            "$addFields": {
                "failed_count": {
                    "$add": [
                        { "$cond": [{ "$lt": ["$ACTAS.CALIF 1° PARC", 70] }, 1, 0] },
                        { "$cond": [{ "$lt": ["$ACTAS.CALIF 2° PARC", 70] }, 1, 0] },
                        { "$cond": [{ "$lt": ["$ACTAS.CALIF 3° PARC", 70] }, 1, 0] }
                    ]
                }
            }
        },
        { "$match": { "failed_count": { "$gte": 2 } } },
        {
            "$group": {
                "_id": "$NOMBRE MATERIA",
                "Total_Reprobados": { "$sum": 1 }
            }
        },
        { "$sort": { "Total_Reprobados": -1 } },
        { "$limit": 10 } # Top 10 para que no sea infinito
    ]
    data_reprobados = list(collection.aggregate(pipeline_reprobados))

    # --- PIPELINE 3: Estadísticas Generales (Alumnos por Carrera y Promedio) ---
    pipeline_general = [
        {
            "$group": {
                "_id": "$CARRERA",
                "Total_Alumnos": { "$sum": 1 },
                "Promedio_General": { "$avg": "$ACTAS.CALIFICACION " }
            }
        },
        {
            "$project": {
                "Carrera": "$_id",
                "Total": "$Total_Alumnos",
                "Promedio": { "$round": ["$Promedio_General", 2] }
            }
        }
    ]
    data_general = list(collection.aggregate(pipeline_general))

    # Renderizar el HTML pasando los datos
    return render_template('dashboard.html',
                           carreras=data_carreras,
                           reprobados=data_reprobados,
                           general=data_general)

if __name__ == '__main__':
    app.run(debug=True, port=5000)