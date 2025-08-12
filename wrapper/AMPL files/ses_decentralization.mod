
param c_inv_conf {DISTRICTS,CONFIGURATIONS} >= 0 default 0;	
param gwp_inv_conf {DISTRICTS,CONFIGURATIONS} >= 0 default 0;

param Districts_config {DISTRICTS,CONFIGURATIONS} default 0;	# Binary vector to force f_c_ID to link the correct configurations to the district

param sc_district{DISTRICTS,CONFIGURATIONS} default 0;
param renovated_surface{DISTRICTS,CONFIGURATIONS} default 0;

# Parametrization of the district units capacity
#param hp_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param pv_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param ng_boiler_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param ac_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param bat_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param elecHeater_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param cogen_dis{DISTRICTS,CONFIGURATIONS} default 0;
#param thermalSolar_dis{DISTRICTS,CONFIGURATIONS} default 0;


param f_mult_dis{DISTRICTS,CONFIGURATIONS,DISTRICT_UNITS} default 0; 

param district_peak_exchange_elec{DISTRICTS,CONFIGURATIONS} default 0;
param district_peak_exchange_ng{DISTRICTS,CONFIGURATIONS} default 0;

#var Price_PV_ID{DISTRICTS} >= 0 default 0; 	# Feedin tariff of the elec produced by the PV add when not parametrise, bascially it is the price of elec from PV add
#var GWP_PV{DISTRICTS} >= 0 default 0;	# GWP for the elec from PV add

# District VARIABLES
var C_inv_conf {DISTRICTS,CONFIGURATIONS} >= 0 default 0;	# Investement costs of each config
var GWP_inv_conf {DISTRICTS,CONFIGURATIONS} >= 0 default 0;	# Total GWP of the selected config

# District units VARIABLES
var F_mult_dis{DISTRICTS,DISTRICT_UNITS} default 0; #district units capacity installed
var SC_district{DISTRICTS} default 0;
var Renovated_Surface{DISTRICTS} default 0;
var Renovated_Surface_percentage default 0;


# District constraints
subject to f_c_ID_constraint{d in DISTRICTS}:
	sum {c in CONFIGURATIONS} f_c_ID[d,c] = 1;		#the districts' shares sum should be equal to unity

subject to F_mult_district_cst{d in DISTRICTS, u in DISTRICT_UNITS}:
	F_mult_dis[d,u] = sum{c in CONFIGURATIONS} (f_mult_dis[d,c,u] * f_c_ID[d,c]);	
subject to SC_district_cst{d in DISTRICTS}:
	SC_district[d] = sum{c in CONFIGURATIONS} (sc_district[d,c] * f_c_ID[d,c]);

subject to renovation_cst{d in DISTRICTS}:	#	m2 of ERA renovated
	Renovated_Surface[d] = sum{c in CONFIGURATIONS} (renovated_surface[d,c] * f_c_ID[d,c]);

subject to renovation_cst_2:	#	% of renovated ERA
	Renovated_Surface_percentage = sum{d in DISTRICTS} (Renovated_Surface[d]);


subject to C_inv_conf_spec {d in DISTRICTS, c in CONFIGURATIONS}:
	C_inv_conf [d,c] = f_c_ID [d,c] * c_inv_conf [d,c];

subject to c_conf:
	C_config = sum {d in DISTRICTS, c in CONFIGURATIONS} C_inv_conf[d,c];

subject to GWP_inv_conf_spec {d in DISTRICTS, c in CONFIGURATIONS}:
	GWP_inv_conf [d,c] = f_c_ID [d,c] * gwp_inv_conf [d,c];

subject to gwp_conf:
	GWP_config = sum {d in DISTRICTS, c in CONFIGURATIONS} (GWP_inv_conf[d,c]);

subject to f_c_ID_constraint2{d in DISTRICTS, c in CONFIGURATIONS}:(f_c_ID[d, c] * Districts_config[d,c]) = 0;


# Additionnal grids constraint for LV and LP from district im-export
subject to grid_power3_LV  {d in DISTRICTS, c in CONFIGURATIONS}:
	F_Mult ['LV_GRID'] >=  district_peak_exchange_elec[d,c]*f_c_ID[d,c] ; # here we have a vector of zeros and a value that is the actual interesting value so we need a max function to select the non zero value..


subject to grid_power3_LP  {d in DISTRICTS, c in CONFIGURATIONS}:
	F_Mult["LP_NG_GRID"] >= district_peak_exchange_ng[d,c]*f_c_ID[d,c];


#var f_pv >= 0;
#subject to f_pv_calc:
#	f_pv = sum {d in DISTRICTS} F_mult_dis[d,'pv_dis'];




