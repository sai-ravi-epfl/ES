
# Share public vs private mobility
param share_mobility_public_min >= 0, <= 1; # % min limit for penetration of public mobility over total mobility 
param share_mobility_public_max >= 0, <= 1; # % max limit for penetration of public mobility over total mobility 

# Share train vs truck in freight transportation
param share_freight_train_min >= 0, <= 1; # % min limit for penetration of train in freight transportation
param share_freight_train_max >= 0, <= 1; # % max limit for penetration of train in freight transportation

var Share_Mobility_Public >= share_mobility_public_min, <= share_mobility_public_max; # %_Public: % of passenger mobility attributed to public transportation
var Share_Freight_Train, >= share_freight_train_min, <= share_freight_train_max; # %_Rail: % of freight mobility attributed to train

param fossil_vec_share_min default 0; # in private passenger mobility
param fossil_vec_share_max default 1;

subject to fuel_vehicle_min:
	sum{i in {"CAR_GASOLINE","CAR_DIESEL"}}Annual_Prod[i] >= fossil_vec_share_min * sum{ii in TECHNOLOGIES_OF_END_USES_TYPE["MOB_PRIVATE_LOCAL"] union TECHNOLOGIES_OF_END_USES_TYPE["MOB_PRIVATE_LONGD"]}Annual_Prod[ii];
subject to fuel_vehicle_max:
	sum{i in {"CAR_GASOLINE","CAR_DIESEL"}}Annual_Prod[i] <= fossil_vec_share_max * sum{ii in TECHNOLOGIES_OF_END_USES_TYPE["MOB_PRIVATE_LOCAL"] union TECHNOLOGIES_OF_END_USES_TYPE["MOB_PRIVATE_LONGD"]}Annual_Prod[ii];

param bus_share_min default 0; # in mobility passenger (including private and public) currently 3.3% https://www.bfs.admin.ch/bfs/en/home/statistics/mobility-transport/passenger-transport/performance.html
param bus_share_max default 1;
subject to bus1:
	sum{i in BUSES}Annual_Prod[i] >= bus_share_min * end_uses_demand_year['MOBILITY_PASSENGER_LOCAL','TRANSPORTATION'];
subject to bus2:
	sum{i in BUSES}Annual_Prod[i] <= bus_share_max * end_uses_demand_year['MOBILITY_PASSENGER_LOCAL','TRANSPORTATION'];

subject to end_uses_t_mobility {l in LAYERS, t in PERIODS}:
	End_Use_Mobility[l, t] = 
		(if l == "MOB_PUBLIC_LOCAL" then
			(end_uses_input["MOBILITY_PASSENGER_LOCAL"] / total_time) * Share_Mobility_Public
		else (if l == "MOB_PUBLIC_LONGD" then
			(end_uses_input["MOBILITY_PASSENGER_LONGD"] / total_time) * Share_Mobility_Public
		else (if l == "MOB_PRIVATE_LOCAL" then
			(end_uses_input["MOBILITY_PASSENGER_LOCAL"] / total_time) * (1 - Share_Mobility_Public)
		else (if l == "MOB_PRIVATE_LONGD" then
			(end_uses_input["MOBILITY_PASSENGER_LONGD"] / total_time) * (1 - Share_Mobility_Public)
		else (if l == "MOB_FREIGHT_RAIL" then
			(end_uses_input["MOBILITY_FREIGHT"] / total_time) * Share_Freight_Train
		else (if l == "MOB_FREIGHT_ROAD" then
			(end_uses_input["MOBILITY_FREIGHT"] / total_time) * (1 - Share_Freight_Train)
		else 
			0))))));




# [Eq. 1.23] Operating strategy in private mobility (to make model more realistic)
# Mobility share is fixed as constant in the different months. This constraint is needed only if c_inv = 0 for mobility.
subject to op_strategy_mob_private {i in TECHNOLOGIES_OF_END_USES_CATEGORY["MOBILITY_PASSENGER_LONGD"] union TECHNOLOGIES_OF_END_USES_CATEGORY["MOBILITY_PASSENGER_LOCAL"] union TECHNOLOGIES_OF_END_USES_CATEGORY["MOBILITY_FREIGHT"], t in PERIODS}:
	F_Mult_t [i, t]  >= sum {t2 in PERIODS} (F_Mult_t [i, t2] * t_op [t2] / total_time);

subject to privatemob_use_pertech1 {j in TECHNOLOGIES_OF_PRIVATEMOB_ALL_DISTANCES, t in PERIODS}: # connexion local/longd
	F_Mult_t [j,t] = sum {i in MODELS_OF_TECHNOLOGIES_OF_PRIVATEMOB_ALL_DISTANCES [j]} F_Mult_t [i,t];	
	