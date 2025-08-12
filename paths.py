import os
path_to_project_root= os.path.dirname(__file__)
path_to_reho = os.path.join(path_to_project_root, 'REHO')
path_to_wrapper = os.path.join(path_to_project_root, 'wrapper')
path_to_es = os.path.join(path_to_wrapper, 'AMPL files')
path_to_data = os.path.join(path_to_project_root, 'scripts', 'data')
path_to_input_map = os.path.join(path_to_wrapper,  'input_map')
path_to_results_REHO = os.path.join(path_to_data, 'results_REHO')
path_to_results_ES = os.path.join(path_to_data, 'results_ES')
path_to_results_qbuilding= os.path.join(path_to_data, 'results_qbuildings')
path_qbuilding_scripts = os.path.join(path_to_project_root, 'qbuildings/GBuildings/data_analysis/typical_district/scripts/data/')  # Used for Suisse.ini
path_qbuilding_map = os.path.join(path_to_project_root, 'qbuildings/GBuildings/data_analysis/typical_district/plotting')  # Used for CH_map.tif, relief.tif #TODO double check some of those might not be used anymore

path_to_snapshot_data_2050 = os.path.join(path_to_project_root, 'snapshot', 'data', 'ES_input', '2050')
path_to_snapshot_results_2050 = os.path.join(path_to_project_root, 'snapshot', 'data', 'ES_output')

path_to_euro_snapshot_data_2050 = os.path.join(path_to_project_root, 'energyscope-eu', '00_model')
