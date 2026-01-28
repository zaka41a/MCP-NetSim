"""
Script principal pour exécuter les simulations MCP-NetSim
Point d'entrée forncer les différents scénarios
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.data.network_data import NetworkDataGenerator
from src.network.network_model import NetworkModel
from src.market.market_model import MarketModel
from src.coupling.coupling_logic import CouplingLogic
from src.scenarios.scenario_manager import ScenarioManager
from src.visualization.visualizer import Visualizer
from src.results.results_export import ResultsExport
from src.renewables.renewable_integration import RenewableIntegration
from src.renewables.storage_model import StorageModel
import pandas as pd
import argparse


def run_scenario(scenario_name: str, verbose: bool = True, save_results: bool = True):
    """
    Exécute un scénario de simulation
    
    Args:
        scenario_name: Nom du scénario ('normal', 'congestion', 'renewable_heavy', 'n1_outage')
        verbose: Afficher les détails
        save_results: Sauvegarder les results
    """
    print(f"\n{'='*70}")
    print(f"SIMULATION DU SCÉNARIO: {scenario_name.upper()}")
    print(f"{'='*70}\n")
    
    # 1. Générer the data network
    data_generator = NetworkDataGenerator()
    
    # 2. Créer le gestionnaire de scénarios
    scenario_manager = ScenarioManager(data_generator)
    
    # 3. Créer the scenario
    if scenario_name == 'normal':
        scenario = scenario_manager.create_scenario_normal()
    elif scenario_name == 'congestion':
        scenario = scenario_manager.create_scenario_congestion()
    elif scenario_name == 'renewable_heavy':
        scenario = scenario_manager.create_scenario_renewable_heavy(renewable_capacity_mw=80.0)
    elif scenario_name == 'n1_outage':
        scenario = scenario_manager.create_scenario_n1_outage(from_bus=1, to_bus=2)
    else:
        print(f"Scénario inconnu: {scenario_name}")
        print(f"Scénarios availables: {scenario_manager.list_available_scenarios()}")
        return None
    
    # 4. Create the modèles
    network_model = NetworkModel(scenario['network_data'])
    market_model = MarketModel(scenario['network_data'])
    
    # 5. Applyr the scenario (pannes de lignes)
    scenario_manager.apply_scenario(scenario, network_model, market_model)
    
    # 6. Créer la logique coupling
    coupling_logic = CouplingLogic(network_model, market_model)
    
    # 7. Résoudre le problème couplé
    results = coupling_logic.solve_coupled_problem(verbose=verbose)
    
    if not results['converged']:
        print(f"\n⚠️  ATTENTION: Le problème n'a pas convergé après {results['iterations']} itérations")
        if 'error' in results:
            print(f"Erreur: {results['error']}")
    
    # 8. Obtenir the data pour visualization
    line_loading_df = network_model.get_line_loading()
    voltage_profile_df = network_model.get_voltage_profile()
    
    # 9. Visualisation
    if save_results:
        visualizer = Visualizer(output_dir=f"results/plots/{scenario_name}")
        visualizer.create_dashboard(results, scenario['network_data'], 
                                   line_loading_df, voltage_profile_df)
        print(f"\n✓ Graphiques sauvegardés dans results/plots/{scenario_name}/")
    
    # 10. Export des results
    if save_results:
        results_export = ResultsExport(output_dir=f"results/data/{scenario_name}")
        export_paths = results_export.export_complete_results(
            results, scenario['network_data'], 
            line_loading_df, voltage_profile_df,
            scenario_name=scenario_name
        )
        print(f"✓ Results exportés dans {export_paths['excel_file']}")
    
    return results


def run_multi_timestep_scenario(scenario_name: str = 'normal', n_hours: int = 24, 
                                verbose: bool = True, save_results: bool = True):
    """
    Exécute une simulation multi-timestep
    
    Args:
        scenario_name: Nom du scénario de base
        n_hours: Nombre d'heures à simuler
        verbose: Afficher les détails
        save_results: Sauvegarder les results
    """
    print(f"\n{'='*70}")
    print(f"SIMULATION MULTI-TIMESTEP: {scenario_name.upper()} ({n_hours} heures)")
    print(f"{'='*70}\n")
    
    # 1. Générer the data
    data_generator = NetworkDataGenerator()
    
    # 2. Créer the scenario
    scenario_manager = ScenarioManager(data_generator)
    if scenario_name == 'normal':
        scenario = scenario_manager.create_scenario_normal()
    elif scenario_name == 'congestion':
        scenario = scenario_manager.create_scenario_congestion()
    elif scenario_name == 'renewable_heavy':
        scenario = scenario_manager.create_scenario_renewable_heavy(renewable_capacity_mw=80.0)
    else:
        scenario = scenario_manager.create_scenario_normal()
    
    # 3. Create the modèles
    network_model = NetworkModel(scenario['network_data'])
    market_model = MarketModel(scenario['network_data'])
    
    # 4. Créer la logique coupling
    coupling_logic = CouplingLogic(network_model, market_model)
    
    # 5. Générer the profiles de charge
    demand_profile = data_generator.create_demand_profile(
        n_hours=n_hours, base_demand=150.0, seed=42
    )
    
    # Convertir en format attendu
    load_profiles = []
    for _, row in demand_profile.iterrows():
        # Distribuer the load sur several buses
        for bus_id, (_, p_mw, q_mvar) in enumerate(scenario['network_data']['loads']):
            if p_mw > 0:
                load_profiles.append({
                    'hour': int(row['hour']),
                    'bus_id': bus_id,
                    'p_mw': p_mw * (row['demand_mw'] / 150.0),  # Ajuster selon profil
                    'q_mvar': q_mvar * (row['demand_mw'] / 150.0)
                })
    
    load_profiles_df = pd.DataFrame(load_profiles)
    
    # 6. Addr renouvelables si nécessaire
    renewable_profiles = None
    if scenario_name == 'renewable_heavy':
        renewable_profile = data_generator.create_renewable_profiles(
            n_hours=n_hours, seed=42
        )
        renewable_profiles = []
        renewable_buses = scenario.get('renewable_buses', [3, 7, 10])
        for _, row in renewable_profile.iterrows():
            for bus_id in renewable_buses:
                renewable_profiles.append({
                    'hour': int(row['hour']),
                    'bus_id': bus_id,
                    'p_available_mw': 30.0 * row['wind_pu']  # 30 MW par bus
                })
        renewable_profiles_df = pd.DataFrame(renewable_profiles)
    else:
        renewable_profiles_df = None
    
    # 7. Résoudre for each pas de temps
    results_df = coupling_logic.solve_multi_timestep(
        load_profiles_df, renewable_profiles_df, verbose=verbose
    )
    
    # 8. Export
    if save_results:
        results_export = ResultsExport(output_dir=f"results/data/{scenario_name}_multitstep")
        export_path = results_export.export_multi_timestep_results(results_df)
        print(f"\n✓ Results multi-timestep exportés dans {export_path}")
        
        # Visualisation
        visualizer = Visualizer(output_dir=f"results/plots/{scenario_name}_multitstep")
        visualizer.plot_multi_timestep_results(results_df)
        print(f"✓ Graphiques sauvegardés dans results/plots/{scenario_name}_multitstep/")
    
    return results_df


def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(
        description='MCP-NetSim: Market Clearing Problem couplé avec analysis network'
    )
    parser.add_argument(
        '--scenario', '-s',
        type=str,
        default='normal',
        choices=['normal', 'congestion', 'renewable_heavy', 'n1_outage'],
        help='Scénario à exécuter'
    )
    parser.add_argument(
        '--multi-timestep', '-m',
        action='store_true',
        help='Exécuter une simulation multi-timestep'
    )
    parser.add_argument(
        '--hours', '-h',
        type=int,
        default=24,
        help='Nombre d\'heures pour simulation multi-timestep'
    )
    parser.add_argument(
        '--no-save',
        action='store_true',
        help='Ne pas sauvegarder les results'
    )
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Mode silencieux (moins de sortie)'
    )
    
    args = parser.parse_args()
    
    save_results = not args.no_save
    verbose = not args.quiet
    
    if args.multi_timestep:
        results = run_multi_timestep_scenario(
            scenario_name=args.scenario,
            n_hours=args.hours,
            verbose=verbose,
            save_results=save_results
        )
    else:
        results = run_scenario(
            scenario_name=args.scenario,
            verbose=verbose,
            save_results=save_results
        )
    
    if results is not None:
        print(f"\n{'='*70}")
        print("SIMULATION TERMINÉE AVEC SUCCÈS")
        print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
