"""
Module forimportation data depuis différentes sources
Permet d'importer des data network depuis CSV, Excel, ou pandapower
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import os


class DataImporter:
    """
    Class for importer des data network depuis différentes sources
    """
    
    def __init__(self):
        """Initialise l'importateur data"""
        self.data_folder = "data"
    
    def import_from_csv(self, folder_path: str) -> Dict:
        """
        Importe des data network depuis des fichiers CSV
        
        Structure attendue du dossier :
        - buses.csv : colonnes [bus_id, vn_kv, type]
        - lines.csv : colonnes [from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km, c_nf_per_km, max_i_ka]
        - loads.csv : colonnes [bus_id, p_mw, q_mvar]
        - generators.csv : colonnes [bus_id, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh]
        - trafos.csv (optional) : colonnes [hv_bus, lv_bus, sn_mva, vn_hv_kv, vn_lv_kv, vk_percent, vkr_percent, pfe_kw, i0_percent]
        
        Args:
            folder_path: Chemin to the dossier contenant les fichiers CSV
            
        Returns:
            Dictionary avec structure network_data
            
        Example:
            >>> importer = DataImporter()
            >>> data = importer.import_from_csv("data/mon_reseau")
            >>> network_model = NetworkModel(data)
        """
        if not os.path.exists(folder_path):
            raise FileNotFoundError(f"Le dossier {folder_path} n'existe pas")
        
        # Lire les fichiers CSV
        buses_file = os.path.join(folder_path, "buses.csv")
        lines_file = os.path.join(folder_path, "lines.csv")
        loads_file = os.path.join(folder_path, "loads.csv")
        gens_file = os.path.join(folder_path, "generators.csv")
        trafos_file = os.path.join(folder_path, "trafos.csv")
        
        # Buses (required)
        if not os.path.exists(buses_file):
            raise FileNotFoundError(f"Fichier buses.csv manquant dans {folder_path}")
        buses_df = pd.read_csv(buses_file)
        buses = buses_df[['bus_id', 'vn_kv', 'type']].values.tolist()
        
        # Lines (required)
        if not os.path.exists(lines_file):
            raise FileNotFoundError(f"Fichier lines.csv manquant dans {folder_path}")
        lines_df = pd.read_csv(lines_file)
        lines = lines_df[['from_bus', 'to_bus', 'length_km', 'r_ohm_per_km', 
                         'x_ohm_per_km', 'c_nf_per_km', 'max_i_ka']].values.tolist()
        
        # Loads (required)
        if not os.path.exists(loads_file):
            raise FileNotFoundError(f"Fichier loads.csv manquant dans {folder_path}")
        loads_df = pd.read_csv(loads_file)
        loads = loads_df[['bus_id', 'p_mw', 'q_mvar']].values.tolist()
        
        # Generators (required)
        if not os.path.exists(gens_file):
            raise FileNotFoundError(f"Fichier generators.csv manquant dans {folder_path}")
        gens_df = pd.read_csv(gens_file)
        generators = gens_df[['bus_id', 'p_mw', 'vm_pu', 'min_p_mw', 
                              'max_p_mw', 'cost_per_mwh']].values.tolist()
        
        # Transformers (optional)
        trafos = []
        if os.path.exists(trafos_file):
            trafos_df = pd.read_csv(trafos_file)
            trafos = trafos_df[['hv_bus', 'lv_bus', 'sn_mva', 'vn_hv_kv', 
                               'vn_lv_kv', 'vk_percent', 'vkr_percent', 
                               'pfe_kw', 'i0_percent']].values.tolist()
        
        return {
            'buses': buses,
            'lines': lines,
            'trafos': trafos,
            'loads': loads,
            'generators': generators
        }
    
    def import_from_excel(self, filepath: str) -> Dict:
        """
        Importe des data network depuis un fichier Excel
        
        Le fichier Excel doit contenir les feuilles suivantes :
        - Buses : colonnes [bus_id, vn_kv, type]
        - Lines : colonnes [from_bus, to_bus, length_km, r_ohm_per_km, x_ohm_per_km, c_nf_per_km, max_i_ka]
        - Loads : colonnes [bus_id, p_mw, q_mvar]
        - Generators : colonnes [bus_id, p_mw, vm_pu, min_p_mw, max_p_mw, cost_per_mwh]
        - Trafos (optional) : colonnes [hv_bus, lv_bus, sn_mva, vn_hv_kv, vn_lv_kv, vk_percent, vkr_percent, pfe_kw, i0_percent]
        
        Args:
            filepath: Chemin to the fichier Excel
            
        Returns:
            Dictionary avec structure network_data
            
        Example:
            >>> importer = DataImporter()
            >>> data = importer.import_from_excel("data/mon_reseau.xlsx")
            >>> network_model = NetworkModel(data)
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Le fichier {filepath} n'existe pas")
        
        # Lire les feuilles Excel
        buses_df = pd.read_excel(filepath, sheet_name='Buses')
        lines_df = pd.read_excel(filepath, sheet_name='Lines')
        loads_df = pd.read_excel(filepath, sheet_name='Loads')
        gens_df = pd.read_excel(filepath, sheet_name='Generators')
        
        buses = buses_df[['bus_id', 'vn_kv', 'type']].values.tolist()
        lines = lines_df[['from_bus', 'to_bus', 'length_km', 'r_ohm_per_km', 
                         'x_ohm_per_km', 'c_nf_per_km', 'max_i_ka']].values.tolist()
        loads = loads_df[['bus_id', 'p_mw', 'q_mvar']].values.tolist()
        generators = gens_df[['bus_id', 'p_mw', 'vm_pu', 'min_p_mw', 
                              'max_p_mw', 'cost_per_mwh']].values.tolist()
        
        # Transformers (optional)
        trafos = []
        try:
            trafos_df = pd.read_excel(filepath, sheet_name='Trafos')
            trafos = trafos_df[['hv_bus', 'lv_bus', 'sn_mva', 'vn_hv_kv', 
                               'vn_lv_kv', 'vk_percent', 'vkr_percent', 
                               'pfe_kw', 'i0_percent']].values.tolist()
        except:
            pass  # Pas de transformateurs
        
        return {
            'buses': buses,
            'lines': lines,
            'trafos': trafos,
            'loads': loads,
            'generators': generators
        }
    
    def import_from_pandapower(self, pp_net) -> Dict:
        """
        Convert un network pandapower existant au format network_data
        
        Args:
            pp_net: Réseau pandapower (object pandapower.network)
            
        Returns:
            Dictionary avec structure network_data
            
        Example:
            >>> import pandapower as pp
            >>> import pandapower.networks as pn
            >>> pp_net = pn.case14()
            >>> importer = DataImporter()
            >>> data = importer.import_from_pandapower(pp_net)
        """
        # Buses
        buses = []
        for idx, row in pp_net.bus.iterrows():
            bus_type = 1  # By default PQ
            # Check if c'est un bus avec generator
            if idx in pp_net.gen.bus.values:
                bus_type = 2  # PV
            # Check if c'est un slack bus
            if idx in pp_net.ext_grid.bus.values:
                bus_type = 3  # Slack
            buses.append([int(idx), float(row['vn_kv']), bus_type])
        
        # Lines
        lines = []
        for idx, row in pp_net.line.iterrows():
            lines.append([
                int(row['from_bus']),
                int(row['to_bus']),
                float(row['length_km']),
                float(row['r_ohm_per_km']),
                float(row['x_ohm_per_km']),
                float(row['c_nf_per_km']),
                float(row['max_i_ka'])
            ])
        
        # Transformers
        trafos = []
        if len(pp_net.trafo) > 0:
            for idx, row in pp_net.trafo.iterrows():
                trafos.append([
                    int(row['hv_bus']),
                    int(row['lv_bus']),
                    float(row['sn_mva']),
                    float(row['vn_hv_kv']),
                    float(row['vn_lv_kv']),
                    float(row['vk_percent']),
                    float(row['vkr_percent']),
                    float(row['pfe_kw']),
                    float(row['i0_percent'])
                ])
        
        # Loads
        loads = []
        for idx, row in pp_net.load.iterrows():
            loads.append([
                int(row['bus']),
                float(row['p_mw']),
                float(row['q_mvar'])
            ])
        
        # Generators
        generators = []
        for idx, row in pp_net.gen.iterrows():
            # Estimer un cost (pandapower n'a pas de cost by default)
            cost = 30.0  # €/MWh by default
            generators.append([
                int(row['bus']),
                float(row['p_mw']),
                float(row['vm_pu']),
                float(row['min_p_mw']) if 'min_p_mw' in row else 0.0,
                float(row['max_p_mw']) if 'max_p_mw' in row else row['p_mw'] * 2,
                cost
            ])
        
        return {
            'buses': buses,
            'lines': lines,
            'trafos': trafos,
            'loads': loads,
            'generators': generators
        }
    
    def export_template_csv(self, output_folder: str):
        """
        Create fichiers CSV templates vides pour faciliter l'importation
        
        Args:
            output_folder: Dossier où créer les templates
            
        Example:
            >>> importer = DataImporter()
            >>> importer.export_template_csv("data/template")
            # Create fichiers buses.csv, lines.csv, etc. with the bonnes colonnes
        """
        os.makedirs(output_folder, exist_ok=True)
        
        # Template Buses
        buses_template = pd.DataFrame(columns=['bus_id', 'vn_kv', 'type'])
        buses_template.loc[0] = [0, 110.0, 3]  # Exemple
        buses_template.to_csv(os.path.join(output_folder, 'buses.csv'), index=False)
        
        # Template Lines
        lines_template = pd.DataFrame(columns=['from_bus', 'to_bus', 'length_km', 
                                               'r_ohm_per_km', 'x_ohm_per_km', 
                                               'c_nf_per_km', 'max_i_ka'])
        lines_template.loc[0] = [0, 1, 10.0, 0.05, 0.15, 0.0, 0.4]  # Exemple
        lines_template.to_csv(os.path.join(output_folder, 'lines.csv'), index=False)
        
        # Template Loads
        loads_template = pd.DataFrame(columns=['bus_id', 'p_mw', 'q_mvar'])
        loads_template.loc[0] = [1, 50.0, 20.0]  # Exemple
        loads_template.to_csv(os.path.join(output_folder, 'loads.csv'), index=False)
        
        # Template Generators
        gens_template = pd.DataFrame(columns=['bus_id', 'p_mw', 'vm_pu', 
                                              'min_p_mw', 'max_p_mw', 'cost_per_mwh'])
        gens_template.loc[0] = [0, 0.0, 1.05, 0.0, 200.0, 25.0]  # Exemple
        gens_template.to_csv(os.path.join(output_folder, 'generators.csv'), index=False)
        
        # Template Trafos (optional)
        trafos_template = pd.DataFrame(columns=['hv_bus', 'lv_bus', 'sn_mva', 
                                                'vn_hv_kv', 'vn_lv_kv', 'vk_percent', 
                                                'vkr_percent', 'pfe_kw', 'i0_percent'])
        trafos_template.to_csv(os.path.join(output_folder, 'trafos.csv'), index=False)
        
        print(f"✅ Templates CSV créés dans : {output_folder}")
        print(f"   - buses.csv")
        print(f"   - lines.csv")
        print(f"   - loads.csv")
        print(f"   - generators.csv")
        print(f"   - trafos.csv")
    
    def validate_network_data(self, network_data: Dict) -> Tuple[bool, List[str]]:
        """
        Valide la structure et la cohérence des data network
        
        Args:
            network_data: Dictionary data network
            
        Returns:
            Tuple (is_valid, list_of_errors)
        """
        errors = []
        
        # Check les clés requireds
        required_keys = ['buses', 'lines', 'loads', 'generators']
        for key in required_keys:
            if key not in network_data:
                errors.append(f"Clé manquante : {key}")
        
        if errors:
            return False, errors
        
        # Check qu'il y a au moins un bus
        if len(network_data['buses']) == 0:
            errors.append("Aucun bus défini")
        
        # Check qu'il y a au moins une load
        if len(network_data['loads']) == 0:
            errors.append("Aucune load définie")
        
        # Check qu'il y a au moins un generator
        if len(network_data['generators']) == 0:
            errors.append("Aucun generator défini")
        
        # Check qu'il y a au moins un slack bus
        slack_buses = [bus for bus in network_data['buses'] if bus[2] == 3]
        if len(slack_buses) == 0:
            errors.append("Aucun slack bus (type=3) défini")
        
        # Check capacity génération vs load
        total_load = sum(load[1] for load in network_data['loads'])
        total_gen_capacity = sum(gen[4] for gen in network_data['generators'])
        
        if total_gen_capacity < total_load:
            errors.append(f"Capacité de génération ({total_gen_capacity:.2f} MW) < Charge totale ({total_load:.2f} MW)")
        
        return len(errors) == 0, errors


# Exemple d'utilisation
if __name__ == "__main__":
    importer = DataImporter()
    
    # Créer des templates
    print("Création de templates CSV...")
    importer.export_template_csv("data/template")
    
    print("\n✅ Templates créés avec succès !")
    print("\nÉditez les fichiers CSV et importez avec :")
    print(">>> data = importer.import_from_csv('data/template')")
