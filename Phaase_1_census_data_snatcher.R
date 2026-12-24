#The goal of this program is to create and export all the census data we need 
#to run the Cote analysis
#load packages
library(tidycensus)
library(dplyr)
library(readr)
#library(plyr) 

#give census key
#census_api_key("e56831a600a3fd7080063b30175f6f331e5b9af6", install = TRUE)

#set variables
state = "California"
state_abr = "CA"

#Let's read in Census Age Group Data
age_group <- read.csv("2020_census_age.csv",
                      fileEncoding="latin1")

print(colnames(age_group))

##############################################################
#############Getting population over the age of 65############
##############################################################

#Let's grab the age group for our state for population aged 65+
state_65 <- age_group[age_group$State == state, ] %>%
  mutate(across(c(All.ages_2020.Population_Number,
                  X65.to.84.years_2020.Population_Number, 
                  X85.to.99.years_2020.Population_Number, 
                  X100.years.and.over_2020.Population_Number), 
                ~as.numeric(gsub(",", "", .)))) %>%  # strip commas and convert to numeric
  mutate(total_over65 = rowSums(across(c(
    X65.to.84.years_2020.Population_Number,
    X85.to.99.years_2020.Population_Number,
    X100.years.and.over_2020.Population_Number
  )))) %>%
  select(State, County, Tract, total_over65, All.ages_2020.Population_Number)  # adjust column names to match yours exactly

state_65 <- state_65 %>% dplyr::rename(
  Survey_Population = All.ages_2020.Population_Number
)

#Let's convert those census tracts to zip codes
crosswalk <- read.csv("/TRACT_ZIP.csv")

###Let's add a column to the state_65 that is the updated GEOID
state_65$GEOID <- as.integer(round(as.numeric(gsub("[^0-9.]", "", state_65$Tract)) *100))
state_65$GEOID <- sprintf("%06d", state_65$GEOID) #Add leading zeros to get out to 6 digits

#Let's add in that county code now
county_code <- read.csv('/st06_ca_cou2020.csv')
state_65_new <- state_65 %>% 
  left_join(county_code %>% select(COUNTYNAME, COUNTYFP), by = c("County" = "COUNTYNAME"))

#Let's adjust the county code to be as wide as we need for creating this GEOID
state_65_new$COUNTYFP <- sprintf("%03d", state_65_new$COUNTYFP) #Add leading zeros to get out to 6 digits

#Let's finish that GEOID
state_65_new <- state_65_new %>%
  mutate(GEOID = as.numeric(paste0("6", COUNTYFP, GEOID)))

state_65_new %>%
  group_by(GEOID) %>%
  count %>%
  filter(n>1)


#Let's match zip codes to census tracts
Cal_65 <- state_65_new %>%
  left_join(crosswalk %>% select(TRACT, ZIP, RES_RATIO), by = c("GEOID" = "TRACT"))

Cal_65$adj_over65 = Cal_65$total_over65*Cal_65$RES_RATIO
Cal_65$adj_pop = Cal_65$Survey_Population*Cal_65$RES_RATIO

Cal_Zip_65 <- Cal_65 %>%
  group_by(ZIP) %>%
  summarise(
    adj_over65      = sum(adj_over65),
    adj_pop      = sum(adj_pop)
  )

Cal_Zip_65$over_65_percent = Cal_Zip_65$adj_over65/Cal_Zip_65$adj_pop

write.csv(Cal_Zip_65, file = "Cal_Zip_65_UPDATED.csv")
###############################################################################

##################################
##Let's get poverty data for this#
##################################

# Load variables for the 2020 5-Year ACS
acs_20_vars <- load_variables(year = 2020, dataset = "acs5", cache = TRUE)

#B17001_002 Codes for people who have been impoverished within the last 12 months 
#B17001_001 Codes for the total population
poverty_zip <- get_acs(
  geography = "tract",
  variables = c("B17001_002", "B17001_001"),
  state = state_abr,
  year = 2020,
  survey = "acs5",
  output = "wide"
)

#remove the zero from the start of yhe GEOID to make it compatible with the crosswalk file
poverty_zip$GEOID <- sub("^0+", "", poverty_zip$GEOID)
poverty_zip$GEOID <- as.numeric(poverty_zip$GEOID)

poverty_zip %>%
  group_by(GEOID) %>%
  count %>%
  filter(n>1)



poverty_zip <- poverty_zip %>%
  left_join(crosswalk %>% select(TRACT, ZIP, RES_RATIO), by = c("GEOID" = "TRACT"))

poverty_zip$poverty_adj <- poverty_zip$B17001_002E*poverty_zip$RES_RATIO
poverty_zip$pop_adj <- poverty_zip$B17001_001E*poverty_zip$RES_RATIO

Cal_Zip_Poverty_12 <- poverty_zip %>%
  group_by(ZIP) %>%
  summarise(
    poverty_adj  = sum(poverty_adj),
    pop_adj      = sum(pop_adj)
  )

Cal_Zip_Poverty_12$poverty_ratio <- (Cal_Zip_Poverty_12$poverty_adj/Cal_Zip_Poverty_12$pop_adj)

write.csv(Cal_Zip_Poverty_12, file = "Cal_Zip_Poverty_12_UPDATED.csv")
################################################################################

#################################
#Combine Death CSV Files
#################################
death1 <- read.csv('2015-2016_Death.csv')
death2 <- read.csv('2017_Death.csv')
death3 <- read.csv('2018-2020_Death.csv')
death4 <- read.csv('2021-2023_Death.csv')
death5 <- read.csv('2024_Death.csv')

big_death <- rbind(death1, death2, death3, death4, death5)

write_csv(big_death, file = 'Big_Death.csv')
################################################################################