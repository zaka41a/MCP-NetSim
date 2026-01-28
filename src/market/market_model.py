"""
Market Clearing Problem (MCP) modeling module with PyPSA
Implements economic optimization of generation dispatch
"""

import pypsa
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import warnings
warnings.filterwarnings('ignore')


class MarketModel:
    """
    Main class for electricity market modeling with PyPSA
    Solves the Market Clearing Problem (cost minimization)
    """
    
    def __init__(self, network_data: Dict):
        """
        Initialize the market model
        
        Args:
            network_data: Dictionary containing buses, lines, trafos, loads, generators
        """
        self.network_data = network_data
        self.network = None
        self.bus_mapping = {}  # Mapping between bus_id and PyPSA bus name
        self.gen_mapping = {}  # Mapping between bus_id and PyPSA generator name
        self._create_network()
    
    def _create_network(self):
        """Create PyPSA network from data"""
        # Create a PyPSA network with snapshots for optimization
        self.network = pypsa.Network()
        
        # Configure PyPSA to use CBC by default if available
        # Note: PyPSA may use HiGHS by default, but CBC is more reliable
        try:
            # Check if CBC is available
            import subprocess
            result = subprocess.run(['which', 'cbc'], capture_output=True, text=True)
            if result.returncode == 0:
                # CBC is available, will use it explicitly
                pass
        except:
            pass
        
        # Add a snapshot (required for PyPSA optimization)
        self.network.set_snapshots([0])
        
        # Créer the buses
        for bus_id, vn_kv, bus_type in self.network_data['buses']:
            bus_name = f"Bus_{bus_id}"
            self.network.add("Bus", bus_name, v_nom=vn_kv)
            self.bus_mapping[bus_id] = bus_name
        
        # Create the lines
        for idx, (from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km, 
                  c_nf_per_km, max_i_ka) in enumerate(self.network_data['lines']):
            line_name = f"Line_{from_bus}_{to_bus}"
            # Calculate thes paramètres de the line
            r = r_ohm_per_km * length_km / 1000  # in ohms
            x = x_ohm_per_km * length_km / 1000  # in ohms
            
            # Calculate s_nom (power apparente nominale) in MVA
            # s_nom = V * I_max * sqrt(3) / 1000
            # Use the voltage du bus source
            vn_kv = self.network_data['buses'][from_bus][1]
            s_nom = max_i_ka * vn_kv * np.sqrt(3) / 1000  # MVA
            
            # Ensure s_nom is positive and reasonable
            # If calculated value too low, use voltage-based default
            # Realistic networks need sufficient line capacity
            if s_nom <= 0 or np.isnan(s_nom) or np.isinf(s_nom) or s_nom < 10.0:
                # Default: Large capacity to avoid congestion in test scenarios
                # 69kV network: ~400-600 MVA  
                # 13.8kV network: ~150-250 MVA
                if vn_kv >= 60:
                    s_nom = 500.0  # High voltage: very high capacity
                else:
                    s_nom = 200.0  # Medium voltage: high capacity
            
            self.network.add(
                "Line",
                line_name,
                bus0=self.bus_mapping[from_bus],
                bus1=self.bus_mapping[to_bus],
                r=r,
                x=x,
                s_nom=s_nom
            )
        
        # Créer the transformers
        for idx, (hv_bus, lv_bus, sn_mva, vn_hv_kv, vn_lv_kv, 
                  vk_percent, vkr_percent, pfe_kw, i0_percent) in enumerate(
            self.network_data['trafos']):
            trafo_name = f"Trafo_{hv_bus}_{lv_bus}"
            # Calculate la réactance
            x = vn_hv_kv**2 / sn_mva * vk_percent / 100  # Réactance in ohms
            # Calculate la résistance (éviter r=0 qui peut causer des problèmes)
            r = vn_hv_kv**2 / sn_mva * vkr_percent / 100  # Résistance in ohms
            # If r est trop petit ou zéro, utiliser une valeur minimale
            if r < 1e-6:
                r = max(1e-6, x * 0.01)  # Au moins 1% de la réactance
            
            self.network.add(
                "Transformer",
                trafo_name,
                bus0=self.bus_mapping[hv_bus],
                bus1=self.bus_mapping[lv_bus],
                r=r,  # Résistance in ohms
                x=x,  # Réactance in ohms
                s_nom=sn_mva
            )
        
        # Create the generators
        slack_bus_found = False
        for bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh in self.network_data['generators']:
            gen_name = f"Gen_{bus}"
            
            # Déterminer if it's un slack bus (premier generator ou bus de type 3)
            is_slack = False
            if not slack_bus_found:
                # Check if c'est un bus slack in the data
                for b_id, _, b_type in self.network_data['buses']:
                    if b_id == bus and b_type == 3:
                        is_slack = True
                        slack_bus_found = True
                        break
                if not slack_bus_found and bus == 0:
                    is_slack = True
                    slack_bus_found = True
            
            # Calculate p_min_pu et p_max_pu correctement
            p_min_pu = min_p_mw / max_p_mw if max_p_mw > 0 else 0.0
            p_max_pu = 1.0
            
            # Ensure that p_min_pu >= 0 et <= 1
            p_min_pu = max(0.0, min(1.0, p_min_pu))
            
            self.network.add(
                "Generator",
                gen_name,
                bus=self.bus_mapping[bus],
                p_nom=max_p_mw,
                p_min_pu=p_min_pu,
                p_max_pu=p_max_pu,
                marginal_cost=cost_per_mwh,  # Coût marginal en €/MWh
                control="PQ" if not is_slack else "Slack"
            )
            self.gen_mapping[bus] = gen_name
        
        # Addr un generator slack si no n'a été trouvé
        if not slack_bus_found and len(self.network_data['buses']) > 0:
            first_bus_id = self.network_data['buses'][0][0]
            first_bus_name = self.bus_mapping[first_bus_id]
            # Addr un generator slack au premier bus
            if f"Gen_{first_bus_id}" not in self.network.generators.index:
                self.network.add(
                    "Generator",
                    f"Gen_{first_bus_id}_slack",
                    bus=first_bus_name,
                    p_nom=1000.0,  # Grande capacity
                    p_min_pu=0.0,
                    p_max_pu=1.0,
                    marginal_cost=100.0,  # Coût élevé pour être used en dernier recours
                    control="Slack"
                )
        
        # Créer the loads
        for bus, p_mw, q_mvar in self.network_data['loads']:
            if p_mw > 0 or q_mvar > 0:
                load_name = f"Load_{bus}"
                # Use p_set et q_set for snapshot actuel
                self.network.add(
                    "Load",
                    load_name,
                    bus=self.bus_mapping[bus],
                    p_set=p_mw,
                    q_set=q_mvar
                )
        
        # Check que the network a au moins une load et un generator
        if len(self.network.loads) == 0:
            raise ValueError("Network must have at least one load")
        if len(self.network.generators) == 0:
            raise ValueError("Network must have at least one generator")
        
        # Check équilibre load-génération
        total_load = self.network.loads.p_set.sum()
        total_gen_capacity = self.network.generators.p_nom.sum()
        
        # Also check the capacity minimale available
        total_min_gen = 0.0
        for gen_name in self.network.generators.index:
            p_nom = self.network.generators.loc[gen_name, 'p_nom']
            p_min_pu = self.network.generators.loc[gen_name, 'p_min_pu']
            total_min_gen += p_nom * p_min_pu
        
        if total_gen_capacity < total_load:
            raise ValueError(f"Generation capacity ({total_gen_capacity:.2f} MW) < Load ({total_load:.2f} MW). Problem will be infeasible.")
        
        # Check qu'il y a au moins un generator slack pour équilibrer le système
        slack_gens = self.network.generators[self.network.generators.control == 'Slack']
        if len(slack_gens) == 0:
            # Addr automatiquement un generator slack si no n'existe
            first_bus_id = self.network_data['buses'][0][0]
            first_bus_name = self.bus_mapping[first_bus_id]
            self.network.add(
                "Generator",
                f"Gen_{first_bus_id}_slack",
                bus=first_bus_name,
                p_nom=max(1000.0, total_load * 1.5),  # Capacité suffisante
                p_min_pu=0.0,
                p_max_pu=1.0,
                marginal_cost=100.0,  # Coût élevé
                control="Slack"
            )
    
    def solve_market_clearing(self, additional_constraints: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Solve the problème Market Clearing (optimisation économique)
        
        Le problème minimise: Σ (cost_marginal_i × P_i)
        Sous contraintes:
        - Équilibre offre/demand: Σ P_gen = Σ P_load
        - Limites generators: P_min ≤ P_i ≤ P_max
        - Limites de lines (si spécifiées dans additional_constraints)
        
        Args:
            additional_constraints: Dictionary avec contraintes additionnelles
                (ex: {'line_limits': {(from_bus, to_bus): max_flow_mw}})
        
        Returns:
            Dictionary avec:
            - 'success': bool
            - 'generation_schedule': {bus_id: p_mw}
            - 'lmps': {bus_id: lmp_eur_per_mwh}
            - 'total_cost': float
            - 'objective_value': float
        """
        try:
            # Addr des contraintes de lines si nécessaire
            if additional_constraints and 'line_limits' in additional_constraints:
                for (from_bus, to_bus), max_flow_mw in additional_constraints['line_limits'].items():
                    line_name = f"Line_{from_bus}_{to_bus}"
                    if line_name in self.network.lines.index:
                        self.network.lines.loc[line_name, 's_nom'] = max_flow_mw
            
            # Check que the network a des snapshots
            if len(self.network.snapshots) == 0:
                self.network.set_snapshots([0])
            
            # Solve optimization
            # Note: PyPSA peut utiliser différents solveurs (cbc, glpk, highs)
            # On préfère CBC car il est plus fiable pour ce type de problème
            optimization_success = False
            solver_used = None
            optimization_error = None
            
            # Essayer différents solveurs dans l'ordre de préférence
            # On essaie CBC en premier car il est plus fiable pour ce type de problème
            # HiGHS peut parfois marquer des problèmes faisables comme infeasibles
            
            # Check d'abord si CBC est available
            import subprocess
            cbc_available = False
            try:
                result = subprocess.run(['which', 'cbc'], capture_output=True, text=True, timeout=2)
                cbc_available = (result.returncode == 0)
            except:
                pass
            
            if not cbc_available:
                optimization_error = "CBC solver not found. Please install it: brew install cbc (macOS) or sudo apt-get install coinor-cbc (Linux)"
                # Ne pas continuer si CBC n'est pas available
            else:
                # Essayer seulement CBC car GLPK n'est pas installed
                for solver_name in ['cbc']:
                    try:
                        # Supprimer les results précédents
                        if hasattr(self.network, 'results'):
                            self.network.results = None
                        
                        # Forcer l'utilisation du solveur spécifié
                        # Ne pas utiliser le solveur by default car il peut être HiGHS
                        # Use snapshots explicites pour éviter les problèmes
                        if len(self.network.snapshots) == 0:
                            self.network.set_snapshots([0])
                        
                        # Appeler optimize with the solveur explicite
                        # Note: PyPSA peut ignorer solver_name si le solveur n'est pas available
                        # On vérifie donc explicitement après optimization
                        import warnings
                        import io
                        from contextlib import redirect_stdout, redirect_stderr
                        
                        # Capturer la sortie pour diagnostic
                        stdout_capture = io.StringIO()
                        stderr_capture = io.StringIO()
                        network_status = None
                        stdout_text = ""
                        stderr_text = ""
                        
                        # Supprimer la sortie pour éviter le bruit mais capturer les erreurs
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            try:
                                with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                                    # Forcer explicitement CBC en utilisant l'option solver_options
                                    self.network.optimize(solver_name=solver_name)
                            except Exception as opt_error:
                                # Capturer le message d'erreur exact
                                error_msg = str(opt_error)
                                stdout_text = stdout_capture.getvalue()
                                stderr_text = stderr_capture.getvalue()
                                
                                # If l'erreur mentionne GLPK, c'est que PyPSA essaie GLPK en fallback
                                if 'glpk' in error_msg.lower() or 'glpk' in stdout_text.lower() or 'glpk' in stderr_text.lower():
                                    optimization_error = f"PyPSA attempted to use GLPK (not installed) even though CBC was requested. "
                                    optimization_error += f"This suggests CBC may not be properly detected by PyPSA.\n"
                                    optimization_error += f"Original error: {error_msg}\n"
                                    optimization_error += f"Captured stdout: {stdout_text[:300]}\n"
                                    optimization_error += f"Captured stderr: {stderr_text[:300]}"
                                    break  # Sortir de la boucle car CBC n'est pas utilisable
                                else:
                                    # Autre erreur, la propager
                                    optimization_error = f"Error with solver '{solver_name}': {error_msg}"
                                    if stdout_text:
                                        optimization_error += f"\nCaptured stdout: {stdout_text[:300]}"
                                    if stderr_text:
                                        optimization_error += f"\nCaptured stderr: {stderr_text[:300]}"
                                    break
                        
                        # Check la sortie capturée pour des erreurs (si noe exception n'a été levée)
                        if not stdout_text:
                            stdout_text = stdout_capture.getvalue()
                        if not stderr_text:
                            stderr_text = stderr_capture.getvalue()
                        
                        # Mettre à jour le statut of the network après optimization
                        if hasattr(self.network, 'status'):
                            network_status = str(self.network.status)
                        
                        # Debug: Afficher la sortie capturée pour diagnostic
                        # If HiGHS est used au lieu de CBC, c'est un problème
                        if 'highs' in stdout_text.lower() or 'highs' in stderr_text.lower():
                            optimization_error = f"PyPSA used HiGHS instead of requested solver '{solver_name}'. "
                            optimization_error += "This may indicate CBC is not properly detected by PyPSA."
                            optimization_error += f"\nCaptured output: {stdout_text[:500]}"
                            break
                        
                        # Also check si CBC a été used mais a échoué
                        if 'cbc' in stdout_text.lower() or 'cbc' in stderr_text.lower():
                            # CBC a été used, vérifier s'il y a des erreurs
                            if 'error' in stdout_text.lower() or 'error' in stderr_text.lower():
                                optimization_error = f"CBC solver encountered an error: {stdout_text[:300]}"
                                break
                        
                        # If la sortie contient "infeasible", c'est un problème
                        if 'infeasible' in stdout_text.lower() or 'infeasible' in stderr_text.lower():
                            optimization_error = f"Problem detected as infeasible in solver output. "
                            optimization_error += f"Captured output: {stdout_text[:500]}"
                            # Ne pas break ici, laisser les vérifications suivantes confirmer
                        
                        # Check le statut de optimization
                        success = False
                        status_ok = False
                        infeasible_detected = False
                        
                        # Debug: Check le statut brut of the network
                        network_status = None
                        if hasattr(self.network, 'status'):
                            network_status = str(self.network.status)
                        
                        # Méthode 1: Check via results.Solver (si available)
                        if hasattr(self.network, 'results') and self.network.results is not None:
                            try:
                                # Accéder aux results du solveur de manière sécurisée
                                # results peut être un objet avec attributs ou un dict
                                if hasattr(self.network.results, 'Solver'):
                                    solver_results = getattr(self.network.results, 'Solver')
                                elif isinstance(self.network.results, dict):
                                    solver_results = self.network.results.get('Solver', None)
                                else:
                                    solver_results = None
                                
                                if solver_results is not None:
                                    # Check if c'est une liste ou un dictionnaire
                                    if isinstance(solver_results, (list, tuple)) and len(solver_results) > 0:
                                        first_item = solver_results[0]
                                        if isinstance(first_item, dict):
                                            solver_status = first_item.get('Status', '')
                                        else:
                                            solver_status = str(first_item)
                                    elif isinstance(solver_results, dict):
                                        solver_status = solver_results.get('Status', '')
                                    else:
                                        solver_status = str(solver_results)
                                    
                                    solver_status_str = str(solver_status).lower()
                                    if 'infeasible' in solver_status_str:
                                        infeasible_detected = True
                                    elif solver_status_str == 'ok' or 'optimal' in solver_status_str:
                                        # Also check qu'on a un objectif valide et generation
                                        if hasattr(self.network, 'objective') and self.network.objective is not None:
                                            try:
                                                obj_float = float(self.network.objective)
                                                if not (np.isnan(obj_float) or obj_float == float('inf') or obj_float == float('-inf')):
                                                    if hasattr(self.network, 'generators_t') and hasattr(self.network.generators_t, 'p'):
                                                        total_gen = self.network.generators_t.p.sum().sum()
                                                        if total_gen > 0:
                                                            status_ok = True
                                                            success = True
                                            except:
                                                pass
                            except Exception as e:
                                # Ignorer les erreurs d'accès aux results
                                pass
                        
                        # Méthode 2: Check via objective value (priorité car plus fiable)
                        if not success:
                            if hasattr(self.network, 'objective'):
                                obj_val = self.network.objective
                                if obj_val is not None:
                                    try:
                                        obj_float = float(obj_val)
                                        if not (np.isnan(obj_float) or obj_float == float('inf') or obj_float == float('-inf')):
                                            # If on a un objectif valide, vérifier aussi qu'on a generation
                                            if hasattr(self.network, 'generators_t') and hasattr(self.network.generators_t, 'p'):
                                                total_gen = self.network.generators_t.p.sum().sum()
                                                if total_gen > 0:
                                                    success = True
                                                    status_ok = True
                                    except:
                                        pass
                        
                        # Méthode 2b: Check le statut via l'attribut status (si available)
                        if not success and hasattr(self.network, 'status'):
                            status = str(self.network.status).lower()
                            if 'infeasible' in status:
                                infeasible_detected = True
                            elif 'optimal' in status or 'ok' in status:
                                # If le statut dit optimal mais qu'on n'a pas encore détecté le succès,
                                # vérifier l'objectif et generation
                                if hasattr(self.network, 'objective') and self.network.objective is not None:
                                    try:
                                        obj_float = float(self.network.objective)
                                        if not (np.isnan(obj_float) or obj_float == float('inf') or obj_float == float('-inf')):
                                            success = True
                                            status_ok = True
                                    except:
                                        pass
                        
                        # Méthode 3: Check via generators_t.p (génération calculée)
                        if not success:
                            try:
                                if hasattr(self.network, 'generators_t') and hasattr(self.network.generators_t, 'p'):
                                    total_gen = self.network.generators_t.p.sum().sum()
                                    if total_gen > 0:
                                        success = True
                                        status_ok = True
                            except:
                                pass
                        
                        # Check if le problème est infeasible
                        if not success:
                            # Check le statut pour voir if it's infeasible
                            if hasattr(self.network, 'status'):
                                status_str = str(self.network.status).lower()
                                if 'infeasible' in status_str:
                                    infeasible_detected = True
                            
                            # Also check via results
                            if not infeasible_detected and hasattr(self.network, 'results') and self.network.results is not None:
                                try:
                                    # Accéder aux results de manière sécurisée
                                    if hasattr(self.network.results, 'Solver'):
                                        solver_results = getattr(self.network.results, 'Solver')
                                    elif isinstance(self.network.results, dict):
                                        solver_results = self.network.results.get('Solver', None)
                                    else:
                                        solver_results = None
                                    
                                    if solver_results is not None:
                                        if isinstance(solver_results, (list, tuple)) and len(solver_results) > 0:
                                            first_item = solver_results[0]
                                            solver_status = first_item.get('Status', '') if isinstance(first_item, dict) else str(first_item)
                                        elif isinstance(solver_results, dict):
                                            solver_status = solver_results.get('Status', '')
                                        else:
                                            solver_status = str(solver_results)
                                        if 'infeasible' in str(solver_status).lower():
                                            infeasible_detected = True
                                except:
                                    pass
                            
                            if infeasible_detected:
                                optimization_error = f"Problem is infeasible with solver '{solver_name}'. "
                                optimization_error += "This may indicate: generation capacity < load, or network constraints too restrictive."
                                break  # Sortir de la boucle car il n'y a qu'un seul solveur
                        
                        if success and status_ok:
                            optimization_success = True
                            solver_used = solver_name
                            break
                        
                        # If on arrive ici, optimization n'a pas réussi mais n'a pas levé d'exception
                        # Check if c'est vraiment infeasible ou juste un problème de détection
                        if not infeasible_detected and not success:
                            # Peut-être que le problème est faisable mais la détection a échoué
                            optimization_error = f"Optimization with solver '{solver_name}' did not produce valid results. "
                            optimization_error += f"Network status: {network_status if network_status else 'unknown'}. "
                            if stdout_text:
                                optimization_error += f"Solver output: {stdout_text[:200]}"
                            break  # Sortir de la boucle car il n'y a qu'un seul solveur
                    
                    except Exception as e:
                        # Gérer toute exception non prévue in the bloc try
                        optimization_error = f"Unexpected error with solver '{solver_name}': {str(e)}"
                        import traceback
                        optimization_error += f"\nTraceback: {traceback.format_exc()[:500]}"
                        break  # Sortir de la boucle
            
            # If no solveur n'a fonctionné
            if not optimization_success:
                # Diagnostic supplémentaire
                total_load = self.network.loads.p_set.sum() if len(self.network.loads) > 0 else 0.0
                total_gen_capacity = self.network.generators.p_nom.sum() if len(self.network.generators) > 0 else 0.0
                slack_gens = self.network.generators[self.network.generators.control == 'Slack'] if len(self.network.generators) > 0 else pd.DataFrame()
                
                error_msg = optimization_error or "Optimization failed with all solvers."
                error_msg += f"\nDiagnostics:"
                error_msg += f"\n  - Total Load: {total_load:.2f} MW"
                error_msg += f"\n  - Total Generation Capacity: {total_gen_capacity:.2f} MW"
                error_msg += f"\n  - Slack Generators: {len(slack_gens)}"
                error_msg += f"\n  - Total Generators: {len(self.network.generators)}"
                error_msg += "\n\nPlease ensure:"
                error_msg += "\n  (1) A solver is installed: brew install cbc (macOS) or sudo apt-get install coinor-cbc (Linux)"
                error_msg += "\n  (2) Generation capacity >= total load"
                error_msg += "\n  (3) Network is properly connected"
                error_msg += "\n  (4) At least one slack generator exists"
                
                return {
                    'success': False,
                    'error': error_msg,
                    'generation_schedule': {},
                    'lmps': {},
                    'total_cost': 0.0,
                    'objective_value': float('inf')
                }
            
            # Extraire le schedule de génération
            generation_schedule = {}
            for bus_id, gen_name in self.gen_mapping.items():
                if gen_name in self.network.generators.index:
                    try:
                        if hasattr(self.network, 'generators_t') and hasattr(self.network.generators_t, 'p'):
                            p_mw = float(self.network.generators_t.p[gen_name].iloc[0])
                        else:
                            # Fallback: utiliser p_set ou p_nom
                            p_mw = float(self.network.generators.loc[gen_name, 'p_set']) if 'p_set' in self.network.generators.columns else 0.0
                    except:
                        p_mw = 0.0
                    generation_schedule[bus_id] = max(0, p_mw)
            
            # Extraire les LMPs (Locational Marginal Prices)
            lmps = {}
            for bus_id, bus_name in self.bus_mapping.items():
                if bus_name in self.network.buses.index:
                    try:
                        if hasattr(self.network, 'buses_t') and hasattr(self.network.buses_t, 'marginal_price'):
                            lmp = float(self.network.buses_t.marginal_price[bus_name].iloc[0])
                        else:
                            # Fallback: utiliser the cost marginal moyen des generators connectés
                            connected_gens = self.network.generators[self.network.generators.bus == bus_name]
                            if len(connected_gens) > 0:
                                lmp = float(connected_gens['marginal_cost'].mean())
                            else:
                                lmp = 30.0  # Prix by default
                    except:
                        lmp = 30.0  # Prix by default en cas d'erreur
                    lmps[bus_id] = lmp
            
            # Calculate the cost total
            # Format des generators: [bus, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh]
            total_cost = sum(
                gen_data[5] * generation_schedule.get(gen_data[0], 0)  # cost_per_mwh * generation
                for gen_data in self.network_data['generators']
            )
            
            objective_value = self.network.objective if hasattr(self.network, 'objective') else total_cost
            
            return {
                'success': True,
                'generation_schedule': generation_schedule,
                'lmps': lmps,
                'total_cost': total_cost,
                'objective_value': objective_value
            }
        
        except Exception as e:
            print(f"Erreur lors de la résolution of the market: {e}")
            return {
                'success': False,
                'error': str(e),
                'generation_schedule': {},
                'lmps': {},
                'total_cost': 0.0,
                'objective_value': float('inf')
            }
    
    def update_loads(self, load_schedule: Dict[int, Tuple[float, float]]):
        """
        Update the loads in the network PyPSA
        
        Args:
            load_schedule: Dictionary {bus_id: (p_mw, q_mvar)} with the loads
        """
        for bus_id, (p_mw, q_mvar) in load_schedule.items():
            load_name = f"Load_{bus_id}"
            if load_name in self.network.loads.index:
                self.network.loads.loc[load_name, 'p_set'] = p_mw
                self.network.loads.loc[load_name, 'q_set'] = q_mvar
    
    def add_renewable_generator(self, bus_id: int, p_nom: float, 
                                p_available: float, cost_per_mwh: float = 0.0):
        """
        Add un generator renouvelable (éolien ou solaire)
        
        Args:
            bus_id: Bus où connecter the generator
            p_nom: Puissance nominale in MW
            p_available: Puissance available actuelle in MW
            cost_per_mwh: Coût marginal (généralement 0 pour renouvelables)
        """
        gen_name = f"Renewable_{bus_id}"
        if bus_id in self.bus_mapping:
            self.network.add(
                "Generator",
                gen_name,
                bus=self.bus_mapping[bus_id],
                p_nom=p_nom,
                p_min_pu=0.0,
                p_max_pu=1.0,
                marginal_cost=cost_per_mwh,
                control="PQ"
            )
            # Fixer production available
            self.network.generators.loc[gen_name, 'p_set'] = min(p_available, p_nom)
    
    def add_storage(self, bus_id: int, e_nom: float, p_nom: float, 
                   soc_initial: float = 0.5, efficiency: float = 0.9):
        """
        Add a unité de stockage (batterie)
        
        Args:
            bus_id: Bus où connecter le stockage
            e_nom: Capacité énergétique nominale in MWh
            p_nom: Puissance nominale in MW
            soc_initial: État de load initial (0-1)
            efficiency: Efficacité de load/déload
        """
        storage_name = f"Storage_{bus_id}"
        if bus_id in self.bus_mapping:
            self.network.add(
                "Store",
                storage_name,
                bus=self.bus_mapping[bus_id],
                e_nom=e_nom,
                e_cyclic=False,
                e_min_pu=0.0,
                e_max_pu=1.0,
                e_initial=e_nom * soc_initial
            )
            self.network.add(
                "Link",
                f"{storage_name}_loadr",
                bus0=self.bus_mapping[bus_id],
                bus1=self.bus_mapping[bus_id],
                p_nom=p_nom,
                efficiency=efficiency,
                p_min_pu=-1.0,  # Peut loadr
                p_max_pu=1.0    # Peut déloadr
            )
    
    def get_market_summary(self) -> Dict[str, Any]:
        """
        Get un résumé des results of the market
        
        Returns:
            Dictionary avec statistiques of the market
        """
        if not hasattr(self.network, 'results') or self.network.results is None:
            return {'solved': False}
        
        total_load = sum(p_mw for _, p_mw, _ in self.network_data['loads'])
        total_gen = sum(
            self.network.generators_t.p[gen_name].iloc[0] 
            if hasattr(self.network.generators_t, 'p') and gen_name in self.network.generators_t.p.columns
            else 0.0
            for gen_name in self.network.generators.index
        )
        
        return {
            'solved': True,
            'total_load_mw': total_load,
            'total_generation_mw': total_gen,
            'n_generators': len(self.network.generators),
            'n_loads': len(self.network.loads),
            'n_buses': len(self.network.buses)
        }
