#This program seeks to join all the data tables together for random forest, inspect
#the na rows and determine which ones to drop before being put thorough the random forest algorithm
library(dplyr)
library(sf)
library(tidyr)

#let's read in all our data
big_death <- read.csv('Big_Death.csv')
population_65 <- read.csv("Cal_Zip_65_UPDATED.csv")
poverty <- read.csv("Cal_Zip_Poverty_12_UPDATED.csv")
zip_class <- read_sf('Combined_zip_codes_with_cdd_classes.shp')
ave_temp_max <- read.csv('Total_tmax_3day_max_by_zip_year_month.csv')
ave_temp_min <- read.csv('Total_tmin_3day_max_by_zip_year_month.csv')
cdd_night <- read.csv('monthly_zip_cdd_tropical_nights.csv')
tmax_anomaly <- read.csv("Monthly_Anomaly_Degrees_Zip_Full.csv")
warm_nights_hot_days <- read.csv("Warm_Nights_and_Hot_Days_Data.csv")
ave_temp <- ave_temp_max %>% left_join(
  ave_temp_min, by = c("zip", "year", "month")
)
kusum_climate_var <- read.csv("data/kusum_climate_variables.csv")

#Let's start cleaning up that data shall we
#colnames(big_death)

#drop irrelevant columns
new_death <- subset(big_death , select = -c(Type_of_Event, Residence_or_Place_of_Death, Last_Data_Refresh))

#rename columns 
new_death <- new_death %>% dplyr::rename(
  Year = Year_of_Death,
  Month = Month_of_Death,
  Zip_Code = ZIP_Code_of_Residence
)

colnames(poverty)
poverty <- poverty %>% dplyr::rename(
  poverty_status = poverty_ratio
)

colnames(population_65)

new_death <- new_death %>% 
  left_join(population_65 %>% select(ZIP, over_65_percent), by = c("Zip_Code" = "ZIP"))

new_death <- new_death %>%
  left_join(poverty %>% select(poverty_status, ZIP), by = c("Zip_Code" = "ZIP"))

colnames(zip_class)
zip_class <- zip_class %>% dplyr::rename(
  class2 = cdd_class_,
  class3 = cdd_clas_1,
  class4 = cdd_clas_2,
  class5 = cdd_clas_3,
  class6 = cdd_clas_4,
  class7 = cdd_clas_5,
  Total_Population = POPULATION
  )

zip_class$ZIP_CODE = as.numeric(sprintf("%05d", as.numeric(zip_class$ZIP_CODE)))
tmax_anomaly$ZIP = as.character(sprintf("%05d", tmax_anomaly$ZIP))
warm_nights_hot_days$ZIP = as.character(sprintf("%05d", warm_nights_hot_days$ZIP))

new_death <- new_death %>% left_join(
  zip_class %>% select(ZIP_CODE, class6, Total_Population),
  by = c("Zip_Code" = "ZIP_CODE")
)
#new_death <- new_death %>% left_join(
#  zip_class %>% select(ZIP_CODE, class2, class3, class4, class5, class6, class7, Total_Population),
#  by = c("Zip_Code" = "ZIP_CODE")
#)

colnames(new_death)

new_death <- subset(new_death , select = -c(geometry))

cdd_night$ZIP <- (sprintf("%05d", as.numeric(cdd_night$ZIP)))
new_death$Zip_Code <- as.character(new_death$Zip_Code)
new_death <- left_join(new_death, cdd_night, by = c("Zip_Code" = "ZIP", "Year", "Month"))

ave_temp$zip <- as.character(ave_temp$zip)
new_death <- left_join(new_death, ave_temp, by = c("Zip_Code" = "zip","Year" = "year", "Month" = "month" ))
new_death <- left_join(new_death, tmax_anomaly, by = c("Zip_Code" = "ZIP","Year" = "year", "Month" = "month" ))
new_death <- left_join(new_death, warm_nights_hot_days, by = c("Zip_Code" = "ZIP","Year" = "year", "Month" = "month" ))


kusum_climate_var$ZIP <- as.character(kusum_climate_var$ZIP)
new_death <- left_join(new_death, kusum_climate_var, by = c("Zip_Code" = "ZIP","Year" = "year", "Month" = "month" ))
#n_distinct(poverty$ZIP)

#n_distinct(ave_temp$zip)
#n_distinct(poverty$ZIP)-n_distinct(ave_temp$zip)
nrow(new_death)
final_death <- new_death %>% drop_na()
nrow(final_death)

final_death <- final_death[final_death$Total_Deaths != "<11", ]
nrow(final_death)
final_death$mortality_rate = (as.numeric(final_death$Total_Deaths)/final_death$Total_Population)*10000
final_death <- final_death %>% drop_na()

final_death <- subset(final_death , select = -c(Total_Deaths, X))
final_death <- subset(final_death , select = -c(X))
write.csv(final_death, file = "data/full_climate_complete_UPDATED_2_0.csv")
colnames(final_death)
################################

