import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
import shap

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder

outpath_name = 'Trial_3_By_Class_2-4'

results = []
all_results = []
all_shap = []

#let's read in that data
#df = pd.read_csv("/Users/eston/Documents/Research/Thesis/Climate Vulnerability/data/heat_wave_death_data_min_max.csv")
df = pd.read_csv('/Users/eston/Documents/Research/Thesis/Climate Vulnerability/data/Phase2_inputs/phase2data_UPDATED.csv')

data = df[["ZIP_CODE", "year",
           "Total65_74percent", "Total75pluspercent", "class6", 
           "zip_male", "zip_black",
           "NDVI.mean", "PM25", 
           "zip_one_person", "zip_renter",        
           "zip_low_ed", "Mortality_Deviation"]]

for seed in range(10):

    for class_num in range(2, 5):
        data_loop = data[data['class6'] == class_num]
        data_X = data_loop[["Total65_74percent", "Total75pluspercent", 
            "zip_male", "zip_black",
            "NDVI.mean", "PM25", 
            "zip_one_person", "zip_renter",        
            "zip_low_ed"]]
        data_Y = data_loop["Mortality_Deviation"]


            #Split the test and training data
        X_train, X_test, y_train, y_test = train_test_split(
                data_X, data_Y,
                test_size=0.3, #Split 70/30 for testing and training
                random_state=seed #Setting the seed
            )
        
        # Keep the original indices
        test_indices = X_test.index

        regressor = RandomForestRegressor(
                n_estimators=100, #100 trees
                random_state=seed, #Setting the seed
                oob_score=True
            )

            #Model outputs
        print(f"Seed {seed} Class {class_num} Results")
        regressor.fit(X_train, y_train)

        # SHAP
        explainer = shap.TreeExplainer(regressor)  # TreeExplainer is faster and more accurate for Random Forests
        shap_values = explainer(X_test)  # compute once and reuse

        shap_df = pd.DataFrame(shap_values.values, columns=X_test.columns)
        shap_df['Seed'] = seed
        shap_df['Class'] = class_num

        all_shap.append(shap_df)

        # Results
        print("Out-of-Bag Score:", regressor.oob_score_)
        y_pred = regressor.predict(X_test)

        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        print("Root Mean Squared Error:", rmse)

        r2 = r2_score(y_test, y_pred)
        print("R-squared:", r2)

        pred_mean = np.average(y_pred)
        pred_sd = np.std(y_pred)
        print(f'Aggregate average mortality: {pred_mean}')
        print(f'Aggregate std of mortality: {pred_sd}')  

        results_row = pd.DataFrame({
            'Seed': [seed],
            'Class': [class_num],
            'RMSE': [rmse],
            'R2': [r2],
            'Prediction_Mean': [pred_mean],
            'Prediction_SD': [pred_sd]
                })
        results.append(results_row) 

        # Create a DataFrame for each seed's predictions
        # Create DataFrame with zip code reference
        pred_df = pd.DataFrame({
            'Seed': seed,
            'Class': class_num,
            'zip_code': data.loc[test_indices, 'ZIP_CODE'].values,  # or whatever column has zip
            'year': data.loc[test_indices, 'year'].values,  # if you have year too
            'y_actual': y_test.values,
            'y_pred': y_pred,
            'residual': y_test.values - y_pred
        })
all_results.append(pred_df)

# Then at the end:
all_results_df = pd.concat(all_results, ignore_index=True)
all_results_df.to_csv(f'RF_Phase_2_Zip_Results_Total_{outpath_name}.csv', index=False)
print("\n")
results_df = pd.concat(results, ignore_index=True)
results_df.to_csv(f'RF_Phase_2_Zip_Results_Summary_{outpath_name}.csv')

final_shap = pd.concat(all_shap, ignore_index=True)
final_shap.to_csv(f'RF_SHAP_All_Zip_{outpath_name}.csv', index=False)
