def apply_cross_scenario(es_model, scope: str, integration_level: str, climate: str, tech_level: str):
    """
    Configures the EnergyScope model according to the CROSS scenario https://sweet-cross.ch/data/.

    Args:
        es_model: the AMPL instance (e.g., es_infra_ch.es_model)
        scope (str): 'domestic' or 'abroad'
        integration_level (str): 'high' or 'low'
        climate (str): 'constant', 'RCP2.6', 'RCP4.5', or 'RCP8.5'
    """

    # --- 1. CO2 Limit ---
    if scope == "domestic":
        es_model.eval("let co2_limit := -5700;")
    elif scope == "abroad":
        es_model.eval("let co2_limit := 0;")
    else:
        raise ValueError("Scope must be either 'domestic' or 'abroad'.")

    # --- 2. Electricity import ---
    if integration_level == "high":
        es_model.eval(
            "let avail['ELECTRICITY_EHV'] := 124392;")  # ~14.2 GW × 8760 h = 124,392 GWh/year 100% NTC capacity
    elif integration_level == "low":
        es_model.eval(
            "let avail['ELECTRICITY_EHV'] := 37318;")  # ~0.3* 14.2 GW × 8760 h = 37318 GWh/year 30% NTC capacity
    else:
        raise ValueError("Integration level must be 'high' or 'low'.")

    # --- 3. Hydrogen import ---
    if integration_level == "high":
        es_model.eval("let avail['H2_EHP'] := 11111;")  # 40 PJ
    else:
        es_model.eval("let avail['H2_EHP'] := 0;")

    # --- 4. Biomass imports ---
    if integration_level == "high":
        es_model.eval("let cross_bio_import_cap := 155560000;")  # 56 PJ
    else:
        es_model.eval("let cross_bio_import_cap := 0;")

    # --- 5. Synthetic fuel imports ---
    if integration_level == "high":
        es_model.eval("let cross_syn_import_cap := 17778;")  # 64 PJ
    else:
        es_model.eval("let cross_syn_import_cap := 0;")

    if climate == "constant":
        es_model.eval("""
        let avail['RES_HYDRO'] := 36000;
        let end_uses_demand_year['HEAT_LOW_T_SH','HOUSEHOLDS'] := 37800;
        let end_uses_demand_year['HEAT_LOW_T_HW','HOUSEHOLDS'] := 6800;
        let end_uses_demand_year['HEAT_LOW_T_SH','SERVICES'] := 16400;
        let end_uses_demand_year['HEAT_LOW_T_HW','SERVICES'] := 2100;
        let end_uses_demand_year['HEAT_HIGH_T','INDUSTRY'] := 2800;
        let end_uses_demand_year['HEAT_LOW_T_SH','INDUSTRY'] := 0;
        let end_uses_demand_year['HEAT_LOW_T_HW','INDUSTRY'] := 370;
        """)
    elif climate == "RCP2.6":
        es_model.eval("""
        let avail['RES_HYDRO'] := 36000;
        let end_uses_demand_year['HEAT_LOW_T_SH','HOUSEHOLDS'] := 35900;
        let end_uses_demand_year['HEAT_LOW_T_HW','HOUSEHOLDS'] := 6000;
        let end_uses_demand_year['HEAT_LOW_T_SH','SERVICES'] := 15600;
        let end_uses_demand_year['HEAT_LOW_T_HW','SERVICES'] := 1800;
        let end_uses_demand_year['HEAT_HIGH_T','INDUSTRY'] := 2600;
        let end_uses_demand_year['HEAT_LOW_T_SH','INDUSTRY'] := 0;
        let end_uses_demand_year['HEAT_LOW_T_HW','INDUSTRY'] := 320;
        """)
    elif climate == "RCP4.5":
        es_model.eval("""
        let avail['RES_HYDRO'] := 35000;
        let end_uses_demand_year['HEAT_LOW_T_SH','HOUSEHOLDS'] := 34500;
        let end_uses_demand_year['HEAT_LOW_T_HW','HOUSEHOLDS'] := 6300;
        let end_uses_demand_year['HEAT_LOW_T_SH','SERVICES'] := 15000;
        let end_uses_demand_year['HEAT_LOW_T_HW','SERVICES'] := 2000;
        let end_uses_demand_year['HEAT_HIGH_T','INDUSTRY'] := 2500;
        let end_uses_demand_year['HEAT_LOW_T_SH','INDUSTRY'] := 0;
        let end_uses_demand_year['HEAT_LOW_T_HW','INDUSTRY'] := 340;
        """)
    elif climate == "RCP8.5":
        es_model.eval("""
        let avail['RES_HYDRO'] := 34000;
        let end_uses_demand_year['HEAT_LOW_T_SH','HOUSEHOLDS'] := 33400;
        let end_uses_demand_year['HEAT_LOW_T_HW','HOUSEHOLDS'] := 7420;
        let end_uses_demand_year['HEAT_LOW_T_SH','SERVICES'] := 14500;
        let end_uses_demand_year['HEAT_LOW_T_HW','SERVICES'] := 2636;
        let end_uses_demand_year['HEAT_HIGH_T','INDUSTRY'] := 2500;
        let end_uses_demand_year['HEAT_LOW_T_SH','INDUSTRY'] := 0;
        let end_uses_demand_year['HEAT_LOW_T_HW','INDUSTRY'] := 428;
        """)
        # --- 6. Technology development assumptions ---
    if tech_level.lower() == "conservative":
        # Disable advanced techs
        es_model.eval("let out_max['WIND'] := 1700;")  # 1.7 TWh/year
        es_model.eval("let avail['WOOD'] := 7200;")
        es_model.eval("let out_max['GEOTHERMAL'] := 0;")
        es_model.eval("let f_max['SEASONAL_TES_HT'] := 0;")
        es_model.eval("let f_max['CO2_EXPORT'] := 0;")
        es_model.eval("let avail['RES_HYDRO'] := 33500;")  # run of river 15.9 TWh + 17.6 TWh Hydropower dams
        es_model.eval("let f_max['HYDRO_STORAGE'] := 8900;")  # or current base
        for tech in ['DAC_HT', 'DAC_LT',
                     'EOR', 'DOGR', 'UNMINEABLE_COAL_SEAM', 'DEEP_SALINE', 'MINES_STORAGE',
                     'DIRECT_USAGE']:
            es_model.eval(f"let f_max['{tech}'] := 0;")  # disabling capture technologies in conservative scenario

    elif tech_level.lower() == "progressive":
        es_model.eval("let out_max['WIND'] := 4300;")  # 4.3 TWh/year
        es_model.eval("let avail['WOOD'] := 10900;")
        es_model.eval("let out_max['GEOTHERMAL'] := 10000;")  # 10 TWh/year
        es_model.eval("let f_max['SEASONAL_TES_HT'] := 20000;")
        es_model.eval("let f_max['CO2_EXPORT'] := 100000;")
        es_model.eval("let avail['RES_HYDRO'] := 37100;")  # run of river 19.5 TWh + 17.6 TWh Hydropower dams
        es_model.eval("let f_max['HYDRO_STORAGE'] := 10800;")  # increase by +1.9 TWh
        for tech in ['DAC_HT', 'DAC_LT',
                     'EOR', 'DOGR', 'UNMINEABLE_COAL_SEAM', 'DEEP_SALINE', 'MINES_STORAGE',
                     'DIRECT_USAGE']:
            es_model.eval(f"let f_max['{tech}'] := 100000;")

    else:
        raise ValueError("tech_level must be either 'conservative' or 'progressive'")

    # --- Define constraints dynamically (only if not already defined) ---
    # commented out the availability of the individual items here for this to work
    es_model.eval("""
    subject to biomass_import_cap:
        sum {i in {"WOOD", "WET_BIOMASS", "WASTE_BIO"}} avail[i] 
        <= domestic_bio_total + cross_bio_import_cap;
    """)

    es_model.eval("""
    subject to combined_fuel_import_cap:
        avail["ETHANOL"] + avail["JETFUEL"] + avail["SNG"]
        <= cross_syn_import_cap;
    """)

    print(f"[CROSS] Scenario applied: scope = {scope}, integration = {integration_level}, climate = {climate}")

    return f"Scope_{scope}_Integration_level_{integration_level}_Climate_{climate}_Tech_{tech_level}"