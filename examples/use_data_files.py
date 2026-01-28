#!/usr/bin/env python3
"""
Exemple d'utilisation des fichiers de données CSV
Montre comment charger et utiliser les données enrichies
"""

import sys
import os
import pandas as pd

# Ajouter le projet au path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.data.data_importer import DataImporter
from src.data.network_data import NetworkDataGenerator
from src.network.network_model import NetworkModel
from src.market.market_model import MarketModel

print("=" * 70)
print("  📊 EXEMPLES D'UTILISATION DES DONNÉES")
print("=" * 70)

# ============================================================================
# EXEMPLE 1: Charger un réseau depuis CSV
# ============================================================================
print("\n1️⃣  CHARGER LE RÉSEAU IEEE 30-BUS DEPUIS CSV")
print("-" * 70)

importer = DataImporter()
network_30 = importer.import_from_csv("data/networks/ieee30")

print(f"✅ Réseau chargé:")
print(f"   - Buses: {len(network_30['buses'])}")
print(f"   - Lignes: {len(network_30['lines'])}")
print(f"   - Générateurs: {len(network_30['generators'])}")
print(f"   - Charges: {len(network_30['loads'])}")

# Validation
is_valid, errors = importer.validate_network_data(network_30)
if is_valid:
    print(f"✅ Validation: OK")
else:
    print(f"❌ Erreurs: {errors}")

# ============================================================================
# EXEMPLE 2: Charger des profils renouvelables
# ============================================================================
print("\n2️⃣  CHARGER PROFILS RENOUVELABLES SAISONNIERS")
print("-" * 70)

for season in ['winter', 'summer']:
    df = pd.read_csv(f"data/profiles/renewable_{season}.csv")
    avg_wind = df['wind_pu'].mean()
    avg_solar = df['solar_pu'].mean()
    print(f"   {season.capitalize():10} - Wind: {avg_wind:.2%} | Solar: {avg_solar:.2%}")

# ============================================================================
# EXEMPLE 3: Analyser le mix de générateurs
# ============================================================================
print("\n3️⃣  ANALYSER LE MIX DE GÉNÉRATEURS")
print("-" * 70)

gen_mix = pd.read_csv("data/profiles/generator_mix.csv")
print(f"   Total capacity: {gen_mix['p_nom'].sum():.0f} MW")
print(f"\n   Par technologie:")
for _, row in gen_mix.iterrows():
    share = row['p_nom'] / gen_mix['p_nom'].sum() * 100
    print(f"     • {row['technology']:12} {row['p_nom']:6.0f} MW ({share:4.1f}%) - {row['cost_per_mwh']:5.1f} €/MWh - {row['co2_kg_per_mwh']:4.0f} kgCO2/MWh")

# ============================================================================
# EXEMPLE 4: Charger profil de demande hebdomadaire
# ============================================================================
print("\n4️⃣  ANALYSER LA DEMANDE HEBDOMADAIRE")
print("-" * 70)

demand_weekly = pd.read_csv("data/profiles/demand_weekly.csv")
print(f"   Total points: {len(demand_weekly)} (7 jours × 24h)")
print(f"   Demande moyenne: {demand_weekly['demand_mw'].mean():.2f} MW")
print(f"   Demande min: {demand_weekly['demand_mw'].min():.2f} MW")
print(f"   Demande max: {demand_weekly['demand_mw'].max():.2f} MW")

# Par jour
print(f"\n   Demande moyenne par jour:")
for day in demand_weekly['day'].unique():
    day_data = demand_weekly[demand_weekly['day'] == day]
    print(f"     {day:10} {day_data['demand_mw'].mean():6.2f} MW")

# ============================================================================
# EXEMPLE 5: Scénarios de prix de combustibles
# ============================================================================
print("\n5️⃣  SCÉNARIOS DE PRIX DE COMBUSTIBLES")
print("-" * 70)

fuel_prices = pd.read_csv("data/profiles/fuel_price_scenarios.csv", index_col=0)
print(f"   {len(fuel_prices)} scénarios disponibles:")
print(fuel_prices.to_string())

# ============================================================================
# EXEMPLE 6: Facteurs d'émission
# ============================================================================
print("\n6️⃣  FACTEURS D'ÉMISSION PAR TECHNOLOGIE")
print("-" * 70)

emissions = pd.read_csv("data/profiles/emission_factors.csv")
print(f"   Top 3 émetteurs de CO2:")
top_3 = emissions.nlargest(3, 'co2_kg_per_mwh')
for _, row in top_3.iterrows():
    print(f"     • {row['technology']:12} {row['co2_kg_per_mwh']:6.0f} kg CO2/MWh")

# ============================================================================
# EXEMPLE 7: Unités de stockage
# ============================================================================
print("\n7️⃣  UNITÉS DE STOCKAGE DISPONIBLES")
print("-" * 70)

storage = pd.read_csv("data/profiles/storage_units.csv")
print(f"   {len(storage)} unités configurées:")
print(f"   Capacité totale: {storage['e_nom_mwh'].sum():.0f} MWh")
print(f"   Puissance totale: {storage['p_nom_mw'].sum():.0f} MW")
print(f"\n   Par technologie:")
for tech in storage['technology'].unique():
    tech_data = storage[storage['technology'] == tech]
    print(f"     • {tech:20} {len(tech_data)} unités - {tech_data['e_nom_mwh'].sum():.0f} MWh")

# ============================================================================
# EXEMPLE 8: Créer un modèle avec le réseau IEEE 30-bus
# ============================================================================
print("\n8️⃣  CRÉER MODÈLE AVEC RÉSEAU IEEE 30-BUS")
print("-" * 70)

try:
    network_model = NetworkModel(network_30)
    market_model = MarketModel(network_30)
    print(f"✅ Modèles créés avec succès !")
    print(f"   NetworkModel: {len(network_model.net.bus)} buses")
    print(f"   MarketModel: {len(market_model.network.buses)} buses PyPSA")
except Exception as e:
    print(f"❌ Erreur: {e}")

print("\n" + "=" * 70)
print("  ✅ TOUTES LES DONNÉES SONT PRÊTES À L'EMPLOI !")
print("=" * 70)

print("\n💡 PROCHAINES ÉTAPES:")
print("   1. Explorez les fichiers CSV dans data/networks/ et data/profiles/")
print("   2. Modifiez les templates dans data/template/")
print("   3. Utilisez DataImporter pour charger vos propres données")
print("   4. Lancez l'interface: python3 -m streamlit run app.py")
EOF
