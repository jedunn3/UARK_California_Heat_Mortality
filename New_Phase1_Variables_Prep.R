library(dplyr)
#This program creates two new variables for testing across the Phase 1 model per
#Kusum's request. Variance and Range of tempreature.

data <- read.csv('Daily_Zip_Tmax_Tmin_Modern_15_24.csv')
#Create the average
data$tave <- (data$tmax+data$tmin)/2

data_summary <- data %>% group_by(ZIP, year, month) %>%
  summarize(
    monthly_range = max(tmax) - min(tmin),
    monthly_var = var(tave)
  )

write.csv(data_summary, "k_climate_variables.csv")
