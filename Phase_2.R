#The goal of this program is to create and export all the census data we need 
#to run the Cote analysis and join it with the other data
#load packages
library(tidycensus)
library(dplyr)
library(readr)
library(stringr)
library(sf)
library(tidyr)

#give census key
#census_api_key("e56831a600a3fd7080063b30175f6f331e5b9af6", install = TRUE)

#set variables
state = "California"
state_abr = "CA"

#Time to get that census age data from the source
######################
#Age Data
######################
census_age <- read.csv('ACS2020_Age.csv')

census_age <- census_age[-1,]
census_age$NAME <- gsub("ZCTA5", "",census_age$NAME)

census_age <- census_age %>% dplyr::rename(
  ZIP_CODE = NAME
)

#No zip codes duplicates here in census_age

census_age <- census_age %>% dplyr::mutate(
  Total65_74 = as.numeric(S0101_C01_015E) + as.numeric(S0101_C01_016E))

census_age <- census_age %>% dplyr::mutate(
  Total_75plus = as.numeric(S0101_C01_017E) +
    as.numeric(S0101_C01_018E) +
    as.numeric(S0101_C01_019E)
)

census_age <- census_age %>% dplyr::mutate(
  Total65_74percent = Total65_74/as.numeric(S0101_C01_001E))
census_age <- census_age %>% dplyr::mutate(
  Total75pluspercent = Total_75plus/as.numeric(S0101_C01_001E))

phase2data <- subset(census_age, select = c("ZIP_CODE", "Total65_74percent", "Total75pluspercent"))
phase2data %>%
  group_by(ZIP_CODE) %>%
  count() %>%
  filter(n > 1)

#no duplicates here

########################
#Time to integrate Class Category data
########################
#Read in file
zip_class <- read_sf('Combined_zip_codes_with_cdd_classes.shp')
#Rename the target columns
zip_class <- zip_class %>% dplyr::rename(
  class6 = cdd_clas_4,
  Total_Population = POPULATION
)

#Reformat zip code to 5 digits
zip_class$ZIP_CODE = as.integer(zip_class$ZIP_CODE)
phase2data$ZIP_CODE = as.integer(phase2data$ZIP_CODE)

class(phase2data$ZIP_CODE)

#join the data to add the class6 columns and Total_Population that we will use later for
  #calculating mortality
phase2dataTEMP <- phase2data %>% left_join(
  zip_class %>% select(ZIP_CODE, class6, Total_Population),
  by = c("ZIP_CODE" = "ZIP_CODE"))


phase2dataTEMP <- subset(phase2dataTEMP, select = -c(geometry))


phase2data <- phase2dataTEMP

phase2data %>%
  group_by(ZIP_CODE) %>%
  count() %>%
  filter(n > 1)

#no duplicates here


#From here on out we're gathering tract level data that will be converted into zip data at the end
#######################
#Gender
#######################
#Let's read in Census Age Group Data
age_group <- read.csv("2020_census_age.csv",
                      fileEncoding="latin1")

print(colnames(age_group))

#Let's get the percentage of males first
California_group <- age_group[age_group$State == state, ]
California_group %>%
  count(Tract) %>%
  filter(n>1)

male_group <- age_group[age_group$State == state, ] %>% select("County", "Tract", "All.ages_Female_Percent" )

male_group$Male_Percent <- (100 - male_group$All.ages_Female_Percent)*0.01

censusTract <- subset(male_group, select = -c(All.ages_Female_Percent))  
censusTract$GEOID <- as.integer(round(as.numeric(gsub("[^0-9.]", "", censusTract$Tract)) *100))
censusTract$GEOID <- sprintf("%06d", censusTract$GEOID) #Add leading zeros to get out to 6 digits
#Let's add in that county code now
county_code <- read.csv('st06_ca_cou2020.csv')
###
nrow(censusTract)

censusTract <- censusTract %>% 
  left_join(county_code %>% select(COUNTYNAME, COUNTYFP), by = c("County" = "COUNTYNAME"))

nrow(censusTract)


###
#Let's adjust the county code to be as wide as we need for creating this GEOID
censusTract$COUNTYFP <- sprintf("%03d", censusTract$COUNTYFP) #Add leading zeros to get out to 6 digits

nrow(censusTract)

#Let's finish that GEOID
censusTract <- censusTract %>%
  mutate(GEOID = as.numeric(paste0("6", COUNTYFP, GEOID)))

censusTract <- subset(censusTract, select = c(GEOID, Male_Percent))
# nrow(censusTract)
# censusTract %>%
#  count(GEOID) %>%
#  filter(n > 1)
##############################
#Race
##############################
#Let's get race next
dec_vars <- load_variables(year = 2020, dataset = "dhc", cache = TRUE)
dec_vars2 <- load_variables(year = 2020, dataset = "pl", cache = TRUE)

#Total population: P2_001N
#Black population variables: 
race_var = c("P2_001N", "P2_006N", "P2_013N", "P2_018N", "P2_019N", "P2_020N", 
             "P2_021N", "P2_029N", "P2_030N", "P2_031N", "P2_032N", "P2_039N", 
             "P2_040N", "P2_041N", "P2_042N", "P2_043N", "P2_044N", "P2_050N",
             "P2_051N", "P2_052N", "P2_053N", "P2_054N", "P2_055N", "P2_060N",
             "P2_061N", "P2_062N", "P2_063N", "P2_066N", "P2_067N", "P2_068N",
             "P2_069N", "P2_071N", "P2_073N")


race <- get_decennial(geography = "tract",
                      variables = race_var,
                      state = state,
                      year = 2020,
                      sumfile = "pl",
                      output = "wide")

race_var_not_total = c("P2_006N", "P2_013N", "P2_018N", "P2_019N", "P2_020N", 
                       "P2_021N", "P2_029N", "P2_030N", "P2_031N", "P2_032N", "P2_039N", 
                       "P2_040N", "P2_041N", "P2_042N", "P2_043N", "P2_044N", "P2_050N",
                       "P2_051N", "P2_052N", "P2_053N", "P2_054N", "P2_055N", "P2_060N",
                       "P2_061N", "P2_062N", "P2_063N", "P2_066N", "P2_067N", "P2_068N",
                       "P2_069N", "P2_071N", "P2_073N")
race[c('Tract', 'County', 'State')] <-
  str_split_fixed(race$NAME, ',', 3)

race$GEOID <- as.numeric(race$GEOID)
race <- race %>% 
  mutate(black_pop = rowSums(all_of(select(race, race_var_not_total))))

race$black_perc <- race$black_pop/race$P2_001N
censusTract <- censusTract %>% left_join(
  race %>% select("GEOID", "black_perc"), by = c("GEOID")
)
nrow(censusTract)
#########################
#Housing
#########################
#1-person households
#1 -person H9_002N
#Total for household size - H9_001N

#Owner occupied 1 person: H12_003N, total owner: H12_002N
#Renter occupied 1 person: H12_011N, total: H12_010N

#Renters
#Total population in occupied housing units: H12_001N
#Total Renters:	H12_010N
#"dhc"
housing_var <- c("H9_002N", "H9_001N", "H12_010N", "H12_001N")
housing <- get_decennial(geography = "tract",
                      variables = housing_var,
                      state = state,
                      year = 2020,
                      sumfile = "dhc",
                      output = "wide")

housing <- housing %>% mutate(
  one_person_house_precent = H9_002N/H9_001N,
  renters_percent = H12_010N/H12_001N
)

housing$GEOID <- as.numeric(housing$GEOID)

censusTract <- censusTract %>% left_join(
  housing %>% select(GEOID, one_person_house_precent, renters_percent), by = "GEOID"
)




#acs_20_vars <- load_variables(year = 2020, dataset = "acs5", cache = TRUE)




#B06009_009
#####################
#Education
####################
#Education variables
#Education Total:B06009_001
#less than high school: B06009_002
#High school diploma: B06009_003

education <- get_acs(geography = "tract",
                      variables = c("B06009_001", "B06009_002", "B06009_003"),
                      state = state,
                      year = 2020,
                      #sumfile = "achs",
                      output = "wide")
colnames(education)
education <- education %>% mutate(
  low_education_percent = (B06009_003E + B06009_002E)/B06009_001E
)

education$GEOID <- as.numeric(education$GEOID)

censusTract <- censusTract %>% left_join(
  education %>% select(GEOID, low_education_percent), by = "GEOID"
)
######################
#Conversion Time to turn the Tract -> Zip and then 
#Add in the final dash of the monthly AC Data
######################
crosswalk <- read.csv("TRACT_ZIP.csv")

censusTract <- censusTract %>%
  distinct(GEOID, .keep_all = TRUE)

census_conversion <- censusTract %>%
  left_join(crosswalk %>% select(TRACT, ZIP, RES_RATIO), by = c("GEOID" = "TRACT"))

names(census_conversion)

census_final <- census_conversion %>%
  group_by(ZIP) %>%
  summarise(
    zip_male       = sum(Male_Percent * RES_RATIO, na.rm = TRUE) / sum(RES_RATIO, na.rm = TRUE),
    zip_black      = sum(black_perc * RES_RATIO, na.rm = TRUE) / sum(RES_RATIO, na.rm = TRUE),
    zip_one_person = sum(one_person_house_precent * RES_RATIO, na.rm = TRUE) / sum(RES_RATIO, na.rm = TRUE),
    zip_renter     = sum(renters_percent * RES_RATIO, na.rm = TRUE) / sum(RES_RATIO, na.rm = TRUE),
    zip_low_ed     = sum(low_education_percent * RES_RATIO, na.rm = TRUE) / sum(RES_RATIO, na.rm = TRUE)
  )

census_final %>%
  filter(if_any(starts_with("zip_"), ~ . > 1 | . < 0))

phase2dataTEMP <- phase2data %>% left_join(
  census_final, by = c("ZIP_CODE" = "ZIP")
)

phase2data <- phase2dataTEMP

#####################
#Punch in the Death Data
#####################
big_death <- read.csv('Big_Death.csv')
new_death <- subset(big_death , select = -c(Type_of_Event, Residence_or_Place_of_Death, Last_Data_Refresh))

new_death <- new_death %>% dplyr::rename(
  Year = Year_of_Death,
  Month = Month_of_Death,
  Zip_Code = ZIP_Code_of_Residence
)

new_death$Zip_Code <- as.integer(new_death$Zip_Code)

###########################
#Combined NDVI and Air Pollution Data
###########################
#I'm grouping these together cause Why not they have very few lines of code to go with them
pm_25_data <- read.csv("PM25_Zip_IDW.csv")
NDVI_data <- read.csv('NDVI_data.csv')

NDVI_data <- subset(NDVI_data, select = -c(X))

adaptive_capacity_data <- left_join(NDVI_data, pm_25_data, by = c("ZIP_CODE" = "ZIP", "year" = "Year", "month" = "Month"))

adaptive_capacity_data <- adaptive_capacity_data %>% left_join(
  new_death, by = c("ZIP_CODE" = "Zip_Code", "year" = "Year", "month" = "Month")
)

###########################
#Final Export
##########################
phase2dataTEMP <- adaptive_capacity_data %>% left_join(phase2data,
                                                       by = c("ZIP_CODE"))
phase2data <- phase2dataTEMP
#phase2dataTEMP <- phase2dataTEMP %>% left_join(
#  phase2data, by = c("Zip_Code"= "ZIP_CODE")
#)

nrow(phase2data)
phase2data<- phase2data %>% drop_na()
nrow(phase2data)

phase2data <- phase2data[phase2data$Total_Deaths != "<11", ]
nrow(phase2data)

phase2data$mortality_rate = (as.numeric(phase2data$Total_Deaths)/phase2data$Total_Population)*10000
phase2dataTEMP <- phase2data %>%
  group_by(ZIP_CODE, year) %>%
  mutate(
    summer_mortality = mean(mortality_rate)
  )

predicted_rates <- read.csv("debug_summary.csv")

names(predicted_rates)

phase2dataTEMP <- phase2dataTEMP %>% left_join(
  predicted_rates %>% select(Class, Mean_Prediction), by = c("class6" = "Class")
)

phase2dataTEMP$Mortality_Deviation <- phase2dataTEMP$summer_mortality - phase2dataTEMP$Mean_Prediction

phase2data <- phase2dataTEMP
write.csv(phase2data, 'phase2data_UPDATED.csv')
names(phase2data)

phase2data %>% group_by(class6) %>%
  count
