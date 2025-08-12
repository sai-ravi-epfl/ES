import pandas as pd
import numpy as np

class DataProcessing():
    """ WIP
    Description:

    -----------
    Inputs:
"""
    def __init__(self, reho_models, district_data):

        self.reho_results = dict()
        for tr in reho_models:
            # self.reho_results[tr] = reho_models[tr].results[tr]
            self.reho_results[tr] = reho_models[tr].results[reho_models[tr].scenario['name']]

        # district_data['percentage'] = district_data['SRE_mio_m2'] / district_data['SRE_mio_m2'].sum()
        district_data.index.names = ["DISTRICTS"]
        self.district_data = district_data
        self.id_district = list(self.reho_results.keys())
        self.id_config = list(self.reho_results[self.id_district[0]].keys())
        self.Config = dict()

    def dict_to_df(self, results, df):
        t = {(d, c): results[d][c][df] for d in results.keys() for c in results[d].keys()}
        df_merged = pd.concat(t.values(), keys=t.keys(), names=['DISTRICTS', 'CONFIGURATIONS'], axis=0)
        return df_merged

    # def format_monthly_profile(self, data, month_TP): # TODO: Test old function and remove it
    #     df = [data.mul(month_TP[i]).groupby(['DISTRICTS', 'CONFIGURATIONS']).sum() for i in range(0, 12)]
    #     # df = [data.mul(month_TP.loc[i,:].values[0]).groupby(['DISTRICTS', 'CONFIGURATIONS']).sum() for i in range(0, 12)]
    #     df = pd.concat(df, axis=1).stack()
    #     df.index.names = ["DISTRICTS", "CONFIGURATIONS", "PERIODS"]
    #     return df

    def format_monthly_profile(self, data, month_TP):
        df_list = []
        for i in range(12):
            if i in month_TP:
                df = data.mul(month_TP[i]).groupby(['DISTRICTS', 'CONFIGURATIONS']).sum()
                df_list.append(df)
            else:
                raise KeyError(f"Key {i} not found in month_TP DataFrame")
        
        df = pd.concat(df_list, axis=1).stack()
        return df

    def get_monthly_values(self):
        t = [1, 744, 672, 744, 720, 744, 720, 744, 744, 720, 744, 720, 744]
        t = np.cumsum(t).tolist()
        df = self.reho_results[self.id_district[0]][self.id_config[0]]["df_Index"]

        month_TP = pd.concat([df.loc[t[i]:t[i + 1] - 1].value_counts()/24 for i in range(0, 12)], axis=1).fillna(0)
        month_TP.loc[(11.0,)] = 0
        month_TP.loc[(12.0,)] = 0
        month_TP.index.names = ['Period']
        month_TP.columns = range(12)

        flows = self.dict_to_df(self.reho_results, "df_Grid_t").xs("Network", level="Hub")
        flows_el = flows.xs('Electricity', level="Layer")
        flows_ng = flows.xs('NaturalGas', level="Layer")

        Elec_import = self.format_monthly_profile(flows_el['Grid_supply'], month_TP)
        Elec_export = self.format_monthly_profile(flows_el['Grid_demand'], month_TP)
        NG_import = self.format_monthly_profile(flows_ng['Grid_supply'], month_TP)
        NG_export = self.format_monthly_profile(flows_ng['Grid_demand'], month_TP)

        monthly_data = pd.concat((Elec_import, Elec_export,  NG_import, NG_export), axis=1)
        monthly_data.columns = ['Elec_import', 'Elec_export', 'Gas_import', 'Gas_export']
        monthly_data.index = monthly_data.index.set_levels(list(monthly_data.index.get_level_values(2).unique()+1), level=2)
        return monthly_data

    def format_df_units(self, data, level):
        df = {}
        names = {'HeatPump': 'hp_dis', 'NG_Boiler': 'ng_boiler_dis', 'Air_Conditioner': 'ac_dis', 'Battery': 'bat_dis',
                 'PV': 'pv_dis', 'NG_Cogeneration': 'cogen_dis', 'ElectricalHeater': 'elecHeater_dis',
                 'ThermalSolar': 'thermalSolar_dis'}

        for unit in names.keys():
            df[unit] = data[data.index.get_level_values(level).str.contains(unit)].groupby(["DISTRICTS", "CONFIGURATIONS"]).sum()
        df = pd.DataFrame.from_dict(df).stack().rename(index=names)
        df.index.names = ["DISTRICTS", "CONFIGURATIONS", "DISTRICT_UNITS"]
        return df

    # def get_renovation_value(self):
    #     idx = self.dict_to_df(self.reho_results, "df_Performance").xs("Network", level="Hub").index
    #     df_renovation = pd.DataFrame([0]*len(idx), index=idx, columns=["renovated_surface"])
    #     df_renovation = df_renovation.mul(self.district_data["percentage"], axis=0)
    #     return df_renovation

    def REHO2ES_function(self):

        df_dis_conf_t = pd.DataFrame()
        df_dis_conf = pd.DataFrame()
        ES_parameters = {}

        # get timesteries
        monthly_data = self.get_monthly_values()
        for key in monthly_data: 
            df_dis_conf_t[key] = monthly_data[key] / 1e6 * self.district_data["upscaling-factor"]
        ES_parameters["timeseries"] = df_dis_conf_t

        # get units
        df_Unit = self.dict_to_df(self.reho_results, "df_Unit")['Units_Mult']
        unit_data = self.format_df_units(df_Unit, level="Unit") / 1e6 * self.district_data["upscaling-factor"]
        ES_parameters["units"] = pd.DataFrame(unit_data, columns=["f_mult_dis"])

        # get KPIs
        df_Performance = self.dict_to_df(self.reho_results, "df_Performance").xs("Network", level="Hub")
        df_dis_conf['c_inv_conf'] = df_Performance.Costs_inv
        df_dis_conf['gwp_inv_conf'] = df_Performance.GWP_constr
        df_dis_conf['sc_district'] = self.dict_to_df(self.reho_results, "df_KPIs").xs("Network", level="Hub").SC.fillna(0)

        df_Grid_t = self.dict_to_df(self.reho_results, "df_Grid_t").xs("Network", level="Hub")
        df_dis_conf['district_peak_exchange_elec'] = df_Grid_t.xs("Electricity", level="Layer")[['Grid_demand', 'Grid_supply']].groupby(["DISTRICTS", "CONFIGURATIONS"]).max().max(axis=1)
        df_dis_conf['district_peak_exchange_ng'] = df_Grid_t.xs("NaturalGas", level="Layer")[['Grid_demand', 'Grid_supply']].groupby(["DISTRICTS", "CONFIGURATIONS"]).max().max(axis=1)
        # df_dis_conf['renovated_surface'] = self.get_renovation_value()

        for key in df_dis_conf:
            if key not in ['sc_district', 'renovated_surface']:
                df_dis_conf[key] = df_dis_conf[key] / 1e6 * self.district_data["upscaling-factor"]
        ES_parameters["district_param"] = df_dis_conf

        self.Config = ES_parameters
        print("Data transformed for EnergyScope implementation")

    def write_results(self, ampl_ES):
        results_ES = {}
        for key in ['F_Mult_t', 'End_Uses', 'F_mult_dis', 'f_c_ID', 'Monthly_Prod', 'Elec_export', 'Elec_import', 'import', "export"]:
            results_ES[key] = self.get_ampl_data(ampl_ES, key, multi_index=True)

        for key in ['C_inv_grid_help', 'Annual_Prod', 'C_op']:
            results_ES[key] = self.get_ampl_data(ampl_ES, key)

        df_C_inv = self.get_ampl_data(ampl_ES, 'C_inv')
        df_C_maint = self.get_ampl_data(ampl_ES, 'C_maint')
        df_Units = self.get_ampl_data(ampl_ES, 'F_Mult')
        results_ES["df_Units"] = pd.concat([df_C_inv, df_C_maint, df_Units], axis=1)

        df_import = self.get_ampl_data(ampl_ES, 'import', multi_index=True)
        df_export = self.get_ampl_data(ampl_ES, 'export', multi_index=True)
        results_ES["df_Grid_t"] = pd.concat([df_import, df_export], axis=1)

        store_in = self.get_ampl_data(ampl_ES, 'Storage_In', multi_index=True)
        store_out = self.get_ampl_data(ampl_ES, 'Storage_Out', multi_index=True)
        results_ES["df_storage"] = pd.concat([store_in, store_out], axis=1)

        pi = self.get_ampl_dual_values_in_pandas(ampl_ES, "layer_balance", multi_index=True)
        days = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
        results_ES["df_Dual_t"] = - pi["layer_balance.dual"].unstack(0).div(days, axis=0)/24
        results_ES["df_Dual"] = self.get_ampl_dual_values_in_pandas(ampl_ES, "f_c_ID_constraint", multi_index=False)
        results_ES["df_Dual"].columns = ["mu"]
        return results_ES


    def get_ampl_data(self, ampl, ampl_name, multi_index=False):
        df = ampl.getData(ampl_name)
        df = df.toPandas()
        if multi_index:
            df.index = pd.MultiIndex.from_tuples(df.index)
        return df


    def get_ampl_dual_values_in_pandas(self, ampl, ampl_name, multi_index):
        df = ampl.getConstraint(ampl_name).getValues().toPandas()
        if multi_index:
            df.index = pd.MultiIndex.from_tuples(df.index)
        return df
