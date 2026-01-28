"""
Coupling module between Market Clearing Problem (PyPSA) and network analysis (pandapower)
Implements iterative loop to ensure physical and economic feasibility
"""

from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
from ..network.network_model import NetworkModel
from ..market.market_model import MarketModel


class CouplingLogic:
    """
    Main class for MCP ↔ Network coupling
    Implements iterative feedback loop between economic optimization and physical analysis
    """
    
    def __init__(self, network_model: NetworkModel, market_model: MarketModel):
        """
        Initialize the coupling logic

        Args:
            network_model: Pandapower network model
            market_model: PyPSA market model
        """
        self.network_model = network_model
        self.market_model = market_model
        self.max_iterations = 20
        self.convergence_tolerance = 1e-3
        self.congestion_threshold = 100.0  # Line loading threshold (%) - start at 100% capacity
        self.voltage_min = 0.95
        self.voltage_max = 1.05
        self.relaxation_factor = 1.1  # Allow 10% overload before applying constraints
    
    def solve_coupled_problem(self, initial_loads: Optional[Dict[int, Tuple[float, float]]] = None,
                              verbose: bool = True) -> Dict[str, Any]:
        """
        Solve the coupled MCP-Network problem iteratively
        
        Algorithme:
        1. Solve le MCP dans PyPSA (optimisation économique)
        2. Inject le dispatch dans pandapower
        3. Calculate the AC power flow
        4. Detect violations (congestion, voltage)
        5. Adjust contraintes et répéter jusqu'à convergence
        
        Args:
            initial_loads: Charges initiales {bus_id: (p_mw, q_mvar)}
            verbose: Afficher les détails de l'itération
            
        Returns:
            Dictionary avec results finaux:
            - 'converged': bool
            - 'iterations': int
            - 'generation_schedule': {bus_id: p_mw}
            - 'lmps': {bus_id: lmp}
            - 'network_summary': dict
            - 'violations': list
        """
        if initial_loads:
            self.market_model.update_loads(initial_loads)
            self.network_model.update_loads(initial_loads)
        
        iteration = 0
        converged = False
        line_constraints = {}  # Contraintes de lines accumulées
        violations = {'congested_lines': [], 'voltage_violations': []}  # Initialiser violations
        
        if verbose:
            print("=" * 60)
            print("DÉBUT DE LA RÉSOLUTION DU PROBLÈME COUPLÉ MCP-RÉSEAU")
            print("=" * 60)
        
        while iteration < self.max_iterations and not converged:
            iteration += 1
            
            if verbose:
                print(f"\n--- Itération {iteration} ---")
            
            # Step 1: Solve MCP in PyPSA
            additional_constraints = {'line_limits': line_constraints} if line_constraints else None
            market_result = self.market_model.solve_market_clearing(additional_constraints)

            if not market_result['success']:
                if verbose:
                    print(f"⚠️  Market optimization failed: {market_result.get('error', 'Unknown error')}")

                # If infeasible and we have line constraints, try relaxing them
                if line_constraints and 'infeasible' in market_result.get('error', '').lower():
                    if verbose:
                        print(f"  → Relaxing line constraints by {self.relaxation_factor:.0%} and retrying...")

                    # Relax all line constraints by relaxation_factor
                    relaxed_constraints = {
                        k: v * self.relaxation_factor for k, v in line_constraints.items()
                    }
                    market_result = self.market_model.solve_market_clearing({'line_limits': relaxed_constraints})

                    if market_result['success']:
                        if verbose:
                            print(f"  ✓ Market optimization succeeded with relaxed constraints")
                        # Update line_constraints with relaxed values
                        line_constraints = relaxed_constraints
                    else:
                        # Still failed, give up on this iteration
                        if verbose:
                            print(f"  ✗ Market still infeasible after relaxation")
                        return {
                            'converged': False,
                            'iterations': iteration,
                            'error': market_result.get('error', 'Market optimization failed'),
                            'generation_schedule': {},
                            'lmps': {},
                            'network_summary': {},
                            'violations': []
                        }
                else:
                    # No line constraints or other error, cannot recover
                    return {
                        'converged': False,
                        'iterations': iteration,
                        'error': market_result.get('error', 'Market optimization failed'),
                        'generation_schedule': {},
                        'lmps': {},
                        'network_summary': {},
                        'violations': []
                    }
            
            if verbose:
                total_cost = market_result.get('total_cost', 0.0)
                gen_schedule = market_result.get('generation_schedule', {})
                print(f"Total market cost: {total_cost:.2f} €")
                print(f"Dispatch: {gen_schedule}")
            
            # Étape 2: Inject le dispatch dans pandapower
            gen_schedule = market_result.get('generation_schedule', {})
            if gen_schedule:
                self.network_model.update_generation(gen_schedule)
            
            # Étape 3: Calculate the AC power flow
            power_flow_converged = self.network_model.run_power_flow()
            
            if not power_flow_converged:
                if verbose:
                    print("⚠️  Le calcul power flow n'a pas convergé")
                # Réinitialiser violations car on ne peut pas les calculer sans power flow
                violations = {'congested_lines': [], 'voltage_violations': []}
                # Essayer de relâcher certaines contraintes ou arrêter
                break
            
            # Étape 4: Detect violations
            congested_lines = self.network_model.detect_congestion(self.congestion_threshold)
            voltage_violations = self.network_model.detect_voltage_violations(
                self.voltage_min, self.voltage_max
            )
            
            violations = {
                'congested_lines': congested_lines,
                'voltage_violations': voltage_violations
            }
            
            if verbose:
                print(f"Congested lines: {len(congested_lines)}")
                print(f"Voltage violations: {len(voltage_violations)}")
            
            # Step 5: Check convergence with smart criteria
            # Accept as converged if:
            # - No violations, OR
            # - Very few congestions (<= 3) with moderate loading (<= 105%), OR
            # - Iterations >= 10 and solution is stable
            
            minor_congestions = len([c for c in congested_lines if c[2] <= 105.0])
            acceptable_congestion = len(congested_lines) <= 3 and minor_congestions == len(congested_lines)
            
            if (len(congested_lines) == 0 and len(voltage_violations) == 0) or acceptable_congestion:
                converged = True
                if verbose:
                    if len(congested_lines) == 0:
                        print("✓ Convergence achieved: no violations detected")
                    else:
                        print(f"✓ Convergence achieved: {len(congested_lines)} minor congestions accepted")
            else:
                # Adjust line constraints for next iteration
                line_loading = self.network_model.get_line_loading()
                for _, row in line_loading.iterrows():
                    from_bus = int(row['from_bus'])
                    to_bus = int(row['to_bus'])
                    loading_percent = row['loading_percent']
                    max_i_ka = row['max_i_ka']

                    # If line is overloaded, reduce capacity gradually
                    if loading_percent > self.congestion_threshold:
                        # Get voltage of bus
                        vn_kv = self.network_model.net.bus.loc[from_bus, 'vn_kv']

                        # Calculate current power flow in MVA
                        current_flow_mva = row['current_ka'] * vn_kv * np.sqrt(3)

                        # Calculate nominal capacity
                        nominal_capacity_mva = max_i_ka * vn_kv * np.sqrt(3)

                        # Set new limit to nominal capacity (not current flow)
                        # This enforces the actual thermal limit instead of penalizing based on current flow
                        new_limit = nominal_capacity_mva

                        # Only add constraint if not already present or if we need to tighten it
                        if (from_bus, to_bus) not in line_constraints or line_constraints[(from_bus, to_bus)] > new_limit:
                            line_constraints[(from_bus, to_bus)] = new_limit

                            if verbose:
                                print(f"  → Line {from_bus}-{to_bus}: limit set to {new_limit:.2f} MVA (loading: {loading_percent:.1f}%)")
        
        # Results finaux
        network_summary = self.network_model.get_network_summary()
        
        # Ensure that market_result existe et a les bonnes clés
        if 'market_result' not in locals() or market_result is None:
            market_result = {
                'generation_schedule': {},
                'lmps': {},
                'total_cost': 0.0,
                'success': False,
                'error': 'Market optimization not completed'
            }
        
        final_result = {
            'converged': converged,
            'iterations': iteration,
            'generation_schedule': market_result.get('generation_schedule', {}),
            'lmps': market_result.get('lmps', {}),
            'total_cost': market_result.get('total_cost', 0.0),
            'network_summary': network_summary,
            'violations': violations,
            'line_constraints_applied': line_constraints,
            'market_result': market_result  # Inclure le résultat of the market pour accès aux erreurs
        }
        
        if verbose:
            print("\n" + "=" * 60)
            print("RÉSULTATS FINAUX")
            print("=" * 60)
            print(f"Convergence: {'✓ OUI' if converged else '✗ NON'}")
            print(f"Itérations: {iteration}")
            total_cost = market_result.get('total_cost', 0.0)
            gen_schedule = market_result.get('generation_schedule', {})
            print(f"Coût total: {total_cost:.2f} €")
            print(f"Total generation: {sum(gen_schedule.values()):.2f} MW")
            if network_summary.get('converged'):
                print(f"Congested lines: {network_summary.get('n_congested_lines', 0)}")
                print(f"Voltage violations: {network_summary.get('n_voltage_violations', 0)}")
        
        return final_result
    
    def solve_multi_timestep(self, load_profilees: pd.DataFrame, 
                            renewable_profilees: Optional[pd.DataFrame] = None,
                            verbose: bool = True) -> pd.DataFrame:
        """
        Solve the problème couplé pour several pas de temps (simulation temporelle)
        
        Args:
            load_profilees: DataFrame with columns [hour, bus_id, p_mw, q_mvar]
            renewable_profilees: DataFrame with columns [hour, bus_id, p_available_mw]
            verbose: Afficher les détails
            
        Returns:
            DataFrame with results for each pas de temps
        """
        results = []
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"SIMULATION MULTI-TIMESTEP ({len(load_profilees)} pas de temps)")
            print(f"{'='*60}")
        
        for hour in load_profilees['hour'].unique():
            if verbose:
                print(f"\n--- Heure {hour} ---")
            
            # Préparer the loads pour cette heure
            hour_loads = load_profilees[load_profilees['hour'] == hour]
            load_dict = {}
            for _, row in hour_loads.iterrows():
                bus_id = int(row['bus_id'])
                p_mw = row['p_mw']
                q_mvar = row.get('q_mvar', p_mw * 0.3)  # Facteur de power by default
                load_dict[bus_id] = (p_mw, q_mvar)
            
            # Addr production renouvelable si available
            if renewable_profilees is not None:
                hour_renewables = renewable_profilees[renewable_profilees['hour'] == hour]
                for _, row in hour_renewables.iterrows():
                    bus_id = int(row['bus_id'])
                    p_available = row['p_available_mw']
                    # Addr comme generator renouvelable
                    self.market_model.add_renewable_generator(
                        bus_id, p_nom=p_available * 1.2,  # 20% de marge
                        p_available=p_available, cost_per_mwh=0.0
                    )
            
            # Solve le problème couplé
            result = self.solve_coupled_problem(initial_loads=load_dict, verbose=False)
            
            # Enregistrer les results
            result['hour'] = hour
            results.append(result)
        
        # Convertir en DataFrame
        results_df = pd.DataFrame(results)
        
        if verbose:
            print(f"\n{'='*60}")
            print("SIMULATION TERMINÉE")
            print(f"{'='*60}")
            print(f"Convergence moyenne: {results_df['converged'].mean()*100:.1f}%")
            print(f"Coût total cumulé: {results_df['total_cost'].sum():.2f} €")
        
        return results_df
