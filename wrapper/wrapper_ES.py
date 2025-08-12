import matplotlib.pyplot as plt
from wrapper.REHO2ES import *
from reho.model.reho import *
from paths import *
from geopandas.tools import geocode
from matplotlib import patheffects

# Data Handling and GIS Libraries
import geopandas as gpd
import pandas as pd
import numpy as np
import rasterio
import rasterio.plot
from rasterio.mask import mask
from geopandas import overlay

# Visualization Libraries
import matplotlib.pyplot as plt
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.colors import to_hex

from geopandas.tools import geocode
from matplotlib import patheffects


class Decentralization():
    """ WIP
    Description:

    -----------
    Inputs:
    district_data : pd.Dataframe
        Information on typical districts. Index are the districts id (transformer)
    reho_models : dict
        Dictionary of reho objects with keys being the districts id (transformer)
"""
    def __init__(self, district_data, reho_models):
        self.reho_models = reho_models
        self.district_data = district_data
        self.results_ES = dict()
        self.iter_ES = 0
        self.max_iter = 3
        self.reduced_cost = pd.DataFrame(index=self.district_data.index)

    def read_ampl_file(self):
        ampl_ES = AMPL(Environment(os.environ["AMPL_PATH"]))
        ampl_ES.set_option("solver", 'gurobiasl')

        ampl_ES.read(os.path.join(path_to_es, "ses_main.mod"))
        #ampl_ES.read(os.path.join(path_to_es, "ses_mobility.mod"))
        #ampl_ES.read(os.path.join(path_to_es, "ses_industry.mod"))
        ampl_ES.read(os.path.join(path_to_es, "ses_heat.mod"))
        ampl_ES.read(os.path.join(path_to_es, "ses_storage.mod"))
        ampl_ES.read(os.path.join(path_to_es, "ses_decentralization.mod"))

        ampl_ES.read_data(os.path.join(path_to_es, "data.dat"))
        ampl_ES.read_data(os.path.join(path_to_es, "techs.dat"))
        #ampl_ES.read_data(os.path.join(path_to_es, "techs_mob.dat"))
        ampl_ES.read_data(os.path.join(path_to_es, "techs_pv.dat"))
        ampl_ES.read(os.path.join(path_to_es, "scenarios.mod"))
        return ampl_ES

    def add_parameters_to_ES(self, ampl_ES, ES_data):
        idx = ES_data["units"].index
        ampl_ES.getSet("DISTRICTS").setValues(list(idx.get_level_values(0).unique()))
        ampl_ES.getSet("CONFIGURATIONS").setValues(list(idx.get_level_values(1).unique()))
        ampl_ES.getSet("DISTRICT_UNITS").setValues(list(idx.get_level_values(2).unique()))

        ES_data['Districts_config'] = [0] * len(ES_data["district_param"])

        for i in ES_data.keys():
            if isinstance(ES_data[i], pd.DataFrame):
                ampl_ES.setData(ES_data[i])
            else:
                ampl_ES.getParameter(i).setValues(ES_data[i])
        return ampl_ES

    def plot_pi(self, pi):
        fig, ax = plt.subplots()
        fig.set_size_inches(9, 9)
        for label in pi:
            plt.plot(pi[label], label=label)
        plt.xlabel("Months", fontsize=16)
        plt.ylabel("Pi [CHF / kWh]", fontsize=16)
        plt.legend(bbox_to_anchor=(0.8, -0.10), ncol=2, fontsize=12)
        plt.tight_layout()
        ax.tick_params(axis="both", labelsize=12)
        plt.show()


    def run_ES(self):
        reho2es = DataProcessing(self.reho_models, self.district_data)
        reho2es.REHO2ES_function()
        ES_data = reho2es.Config
        ES_data["tariff_import"] = pd.DataFrame([0.06, 0.02], index=["ELECTRICITY_HV", "NG_HP"], columns=["tariff_import"])
        ES_data["tariff_export"] = pd.DataFrame([0.01, 0.01], index=["ELECTRICITY_HV", "NG_HP"], columns=["tariff_export"]) # GW/month

        ampl_ES = self.read_ampl_file()
        ampl_ES = self.add_parameters_to_ES(ampl_ES, ES_data)
        ampl_ES.solve()
        results_ES = reho2es.write_results(ampl_ES)
        self.results_ES[self.iter_ES] = results_ES


    def run_reho(self):
        for tr in self.reho_models:
            config_id = list(self.reho_models[tr].results[self.reho_models[tr].scenario['name']].keys())[-1] + 1
            pi = np.round(self.results_ES[self.iter_ES-1]["df_Dual_t"][["ELECTRICITY_LV", 'NG_LP']], 5)
            self.reho_models[tr].scenario['Objective'] = 'TOTEX'
            self.reho_models[tr].infrastructure.Grids_Parameters["Cost_supply_cst"] = pi.mean().values
            self.reho_models[tr].infrastructure.Grids_Parameters["Cost_demand_cst"] = pi.mean().values * (1 - 1e-4)
            self.reho_models[tr].single_optimization(config_id)
            self.reho_models[tr].initialize_optimization_tracking_attributes()

    def check_termination_criteria(self):
        tr = list(self.reho_models.keys())[0]
        config_id = list(self.reho_models[tr].results[self.reho_models[tr].scenario['name']].keys())[-1]
        reho2es = DataProcessing(self.reho_models, self.district_data)

        # dual values
        mu = self.results_ES[self.iter_ES]["df_Dual"]
        pi = self.results_ES[self.iter_ES]["df_Dual_t"]

        # OPEX
        df = reho2es.get_monthly_values().xs(config_id, level="CONFIGURATIONS")
        C_op = pi["ELECTRICITY_LV"].mul(df["Elec_import"] - df["Elec_export"], level=1) + pi["NG_LP"].mul(df["Gas_import"] - df["Gas_export"], level=1)
        C_op = C_op.groupby(level="DISTRICTS").sum() / 1e6 * self.district_data["scale-up"][tr]

        # CAPEX
        df_Performance = reho2es.dict_to_df(reho2es.reho_results, "df_Performance").xs("Network", level="Hub").xs(config_id, level="CONFIGURATIONS")
        C_inv = df_Performance["Costs_inv"] / 1e6 * self.district_data["scale-up"][tr]

        # check termination criteria
        self.reduced_cost[self.iter_ES] = C_inv + C_op - mu["mu"]
        optimal_criteria = (self.reduced_cost[self.iter_ES] >= 0).all()
        return optimal_criteria

    def execute_decentralization(self):
        print('ES INITIATION')
        self.run_ES()

        # Iteration
        while self.iter_ES < self.max_iter:  # last iteration is used to run the binary MP.
            self.iter_ES += 1
            print('REHO ITERATION, Iter:', self.iter_ES)
            self.run_reho()
            print('ES ITERATION, Iter:', self.iter_ES)
            self.run_ES()
            if self.check_termination_criteria():
                break
        print("End")


    def save_decentralization(self, filename='results', erase_file=True, save_reho_config=False):
        try:
            os.makedirs(path_to_results_ES)
        except OSError:
            if not os.path.isdir(path_to_results_ES):
                raise

        result_file_name = str(filename) + '.pickle'
        counter = 0
        while os.path.isfile(path_to_results_ES + '/results/' + result_file_name) and not erase_file:
            counter += 1
            result_file_name = str(filename) + '_' + str(counter) + '.pickle'

        result_file_path = path_to_results_ES + '/results/' + result_file_name
        f = open(result_file_path, 'wb')
        pickle.dump(self.results_ES, f)
        f.close()

        if save_reho_config:
            save_reho(self.reho_models, filename=filename+'_reho', erase_file=erase_file, path_folder=path_to_results_ES)


def save_reho(results, filename='results', erase_file=True, path_folder=path_to_results_REHO):
        try:
            os.makedirs(path_folder)
        except OSError:
            if not os.path.isdir(path_folder):
                raise

        result_file_name = str(filename) + '.pickle'
        counter = 0
        while os.path.isfile(path_folder + '/results/' + result_file_name) and not erase_file:
            counter += 1
            result_file_name = str(filename) + '_' + str(counter) + '.pickle'

        result_file_path = path_folder + '/results/' + result_file_name
        f = open(result_file_path, 'wb')
        pickle.dump(results, f)
        f.close()



