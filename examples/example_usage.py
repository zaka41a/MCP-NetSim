"""
Exemple d'utilisation du projet MCP-NetSim
Démontre comment utiliser les modules individuellement
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.network_data import NetworkDataGenerator
from src.network.network_model import NetworkModel
from src.market.market_model import MarketModel
from src.coupling.coupling_logic import CouplingLogic
from src.renewables.renewable_integration import RenewableIntegration
from src.visualization.visualizer import Visualizer
from src.results.results_export import ResultsExport


def example_basic_usage():
    """Exemple d'utilisation basique"""
    print("=" * 60)
    print("EXEMPLE 1: Utilisation basique")
    print("=" * 60)
    
    # 1. Générer les données de réseau
    data_generator = NetworkDataGenerator()
    network_data = data_generator.create_ieee_14_bus_network()
    
    # 2. Créer les modèles
    network_model = NetworkModel(network_data)
    market_model = MarketModel(network_data)
    
    # 3. Créer la logique de couplage
    coupling_logic = CouplingLogic(network_model, market_model)
    
    # 4. Résoudre le problème couplé
    results = coupling_logic.solve_coupled_problem(verbose=True)
    
    # 5. Afficher les résultats
    print("\nRésultats:")
    print(f"  Convergence: {results['converged']}")
    print(f"  Coût total: {results['total_cost']:.2f} €")
    print(f"  Génération: {results['generation_schedule']}")
    
    return results


def example_with_renewables():
    """Exemple avec intégration de renouvelables"""
    print("\n" + "=" * 60)
    print("EXEMPLE 2: Avec énergies renouvelables")
    print("=" * 60)
    
    # 1. Générer les données
    data_generator = NetworkDataGenerator()
    network_data = data_generator.create_ieee_14_bus_network()
    
    # 2. Créer les modèles
    network_model = NetworkModel(network_data)
    market_model = MarketModel(network_data)
    
    # 3. Ajouter des générateurs renouvelables
    renewable_profile = data_generator.create_renewable_profiles(n_hours=24, seed=42)
    
    # Ajouter une ferme éolienne au bus 3
    wind_available = 30.0 * renewable_profile.iloc[0]['wind_pu']
    market_model.add_renewable_generator(
        bus_id=3,
        p_nom=50.0,
        p_available=wind_available,
        cost_per_mwh=0.0
    )
    
    # 4. Résoudre
    coupling_logic = CouplingLogic(network_model, market_model)
    results = coupling_logic.solve_coupled_problem(verbose=True)
    
    print(f"\nGénération renouvelable disponible: {wind_available:.2f} MW")
    print(f"Coût total: {results['total_cost']:.2f} €")
    
    return results


def example_visualization():
    """Exemple de visualisation"""
    print("\n" + "=" * 60)
    print("EXEMPLE 3: Visualisation des résultats")
    print("=" * 60)
    
    # Résoudre un problème
    data_generator = NetworkDataGenerator()
    network_data = data_generator.create_ieee_14_bus_network()
    network_model = NetworkModel(network_data)
    market_model = MarketModel(network_data)
    coupling_logic = CouplingLogic(network_model, market_model)
    results = coupling_logic.solve_coupled_problem(verbose=False)
    
    # Obtenir les données pour visualisation
    line_loading_df = network_model.get_line_loading()
    voltage_profile_df = network_model.get_voltage_profile()
    
    # Créer les visualisations
    visualizer = Visualizer(output_dir="results/plots/example")
    visualizer.create_dashboard(results, network_data, line_loading_df, voltage_profile_df)
    
    print("Graphiques créés dans results/plots/example/")
    
    return results


def example_export():
    """Exemple d'export des résultats"""
    print("\n" + "=" * 60)
    print("EXEMPLE 4: Export des résultats")
    print("=" * 60)
    
    # Résoudre un problème
    data_generator = NetworkDataGenerator()
    network_data = data_generator.create_ieee_14_bus_network()
    network_model = NetworkModel(network_data)
    market_model = MarketModel(network_data)
    coupling_logic = CouplingLogic(network_model, market_model)
    results = coupling_logic.solve_coupled_problem(verbose=False)
    
    # Obtenir les données
    line_loading_df = network_model.get_line_loading()
    voltage_profile_df = network_model.get_voltage_profile()
    
    # Exporter
    results_export = ResultsExport(output_dir="results/data/example")
    export_paths = results_export.export_complete_results(
        results, network_data, line_loading_df, voltage_profile_df,
        scenario_name="example"
    )
    
    print(f"Résultats exportés dans: {export_paths['excel_file']}")
    
    return results


if __name__ == "__main__":
    # Exécuter les exemples
    example_basic_usage()
    example_with_renewables()
    example_visualization()
    example_export()
    
    print("\n" + "=" * 60)
    print("TOUS LES EXEMPLES TERMINÉS")
    print("=" * 60)
