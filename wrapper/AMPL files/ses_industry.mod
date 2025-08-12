
subject to end_uses_t_industry {l in LAYERS, t in PERIODS}:
	End_Use_Industry[l, t] = 
		(if l == "MOB_AVIATION" then
			end_uses_input["MOBILITY_AVIATION"] / total_time
		else (if l == "METHANOL" then
			end_uses_input["METHANOL"] / total_time
		else (if l == "PHENOL" then
			end_uses_input["PHENOL"] / total_time
		else (if l == "ACETIC_ACID" then
			end_uses_input["ACETIC_ACID"] / total_time
		else (if l == "ACETONE" then
			end_uses_input["ACETONE"] / total_time
		else (if l == "PE" then
			end_uses_input["PE"] / total_time
		else (if l == "PET" then
			end_uses_input["PET"] / total_time
		else (if l == "PVC" then
			end_uses_input["PVC"] / total_time
		else (if l == "PP" then
			end_uses_input["PP"] / total_time
		else (if l == "PS" then
			end_uses_input["PS"] / total_time
		else (if l == "ALUMINUM" then
			end_uses_input["ALUMINUM"] / total_time
		else (if l == "PAPER" then
			end_uses_input["PAPER"] / total_time
		else (if l == "CEMENT" then
			end_uses_input["CEMENT"] / total_time
		else (if l == "STEEL" then
			end_uses_input["STEEL"] / total_time
		else (if l == "FOOD" then
			end_uses_input["FOOD"] / total_time
		else 
			0)))))))))))))));









