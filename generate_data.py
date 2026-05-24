import math
import random
import csv
import os

# Set seed for reproducibility
random.seed(42)

def generate_spectroscopy():
    print("Generating spectroscopy.csv...")
    wavelengths = range(400, 801, 1) # 400nm to 800nm
    
    # Define peaks: (mu, sigma, amplitude) for three samples
    peaks_A = [(480, 15, 0.8), (620, 25, 0.6), (710, 10, 0.4)]
    peaks_B = [(485, 12, 0.9), (580, 20, 0.3), (625, 20, 0.5), (715, 12, 0.35)]
    peaks_C = [(500, 30, 0.4), (670, 40, 0.7)]
    
    data = []
    for wl in wavelengths:
        # Base line drift (slanted background)
        drift_A = 0.001 * wl + 0.1
        drift_B = 0.0008 * wl + 0.2
        drift_C = 0.0012 * wl + 0.05
        
        # Calculate peak intensities
        y_A = drift_A + sum(amp * math.exp(-((wl - mu)**2) / (2 * sig**2)) for mu, sig, amp in peaks_A)
        y_B = drift_B + sum(amp * math.exp(-((wl - mu)**2) / (2 * sig**2)) for mu, sig, amp in peaks_B)
        y_C = drift_C + sum(amp * math.exp(-((wl - mu)**2) / (2 * sig**2)) for mu, sig, amp in peaks_C)
        
        # Add random noise
        y_A += random.gauss(0, 0.005)
        y_B += random.gauss(0, 0.006)
        y_C += random.gauss(0, 0.004)
        
        data.append({
            'Wavelength': wl,
            'Sample_A': round(y_A, 4),
            'Sample_B': round(y_B, 4),
            'Sample_C': round(y_C, 4)
        })
        
    os.makedirs('sample_data', exist_ok=True)
    with open('sample_data/spectroscopy.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['Wavelength', 'Sample_A', 'Sample_B', 'Sample_C'])
        writer.writeheader()
        writer.writerows(data)

def generate_dose_response():
    print("Generating dose_response.csv...")
    # Concentrations in Molar, ranging from 1e-9 to 1e-3
    concs = [1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3]
    
    # 4-parameter logistic curve parameters: (bottom, top, logEC50, hill_slope)
    # logEC50 is log10 of EC50
    params_A = (5.0, 98.0, -7.0, -1.2)   # Highly potent
    params_B = (15.0, 95.0, -5.5, -0.9)  # Medium potent
    params_C = (60.0, 99.0, -4.0, -0.5)  # Weakly active
    
    data = []
    for c in concs:
        log_c = math.log10(c)
        
        # Fit logic: y = bottom + (top - bottom) / (1 + 10^((logEC50 - log_c) * hill_slope))
        def response(p):
            bot, top, log50, hill = p
            return bot + (top - bot) / (1.0 + 10**((log50 - log_c) * hill))
            
        y_A = response(params_A) + random.gauss(0, 2.5)
        y_B = response(params_B) + random.gauss(0, 2.0)
        y_C = response(params_C) + random.gauss(0, 3.0)
        
        data.append({
            'Concentration_M': c,
            'Compound_A': round(max(0, min(100, y_A)), 2),
            'Compound_B': round(max(0, min(100, y_B)), 2),
            'Compound_C': round(max(0, min(100, y_C)), 2)
        })
        
    os.makedirs('sample_data', exist_ok=True)
    with open('sample_data/dose_response.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['Concentration_M', 'Compound_A', 'Compound_B', 'Compound_C'])
        writer.writeheader()
        writer.writerows(data)

def generate_high_dim_cells():
    print("Generating high_dim_cells.csv...")
    treatments = ['Control', 'Drug_A', 'Drug_B']
    data = []
    
    # Generate 50 cells per treatment group
    cell_counter = 1
    for tr in treatments:
        for _ in range(50):
            # Generate correlated cellular morphology features
            if tr == 'Control':
                cell_area = random.gauss(500, 50)
                perimeter = 3.5 * math.sqrt(cell_area) + random.gauss(0, 5)
                elongation = random.uniform(1.0, 1.4)
                intensity = random.gauss(100, 10)
                nuclear_vol = 0.3 * cell_area + random.gauss(0, 15)
                motility = random.gauss(2.0, 0.4)
            elif tr == 'Drug_A': # Apoptotic-like: shrunken, brighter fluorescence
                cell_area = random.gauss(200, 30)
                perimeter = 3.8 * math.sqrt(cell_area) + random.gauss(0, 4)
                elongation = random.uniform(1.0, 1.2)
                intensity = random.gauss(280, 25)
                nuclear_vol = 0.2 * cell_area + random.gauss(0, 8)
                motility = random.gauss(0.4, 0.15)
            else: # Drug_B: spread out, migratory, elongated
                cell_area = random.gauss(850, 80)
                perimeter = 4.8 * math.sqrt(cell_area) + random.gauss(0, 12)
                elongation = random.uniform(1.8, 3.2)
                intensity = random.gauss(120, 15)
                nuclear_vol = 0.25 * cell_area + random.gauss(0, 20)
                motility = random.gauss(4.2, 0.6)
                
            # Derived feature viability
            viability = 95.0 - (20.0 if tr == 'Drug_B' else 0.0) - (75.0 if tr == 'Drug_A' else 0.0) + random.gauss(0, 3)
            viability = max(0, min(100, viability))
            
            data.append({
                'Cell_ID': f'Cell_{cell_counter:03d}',
                'Treatment': tr,
                'Cell_Area_um2': round(cell_area, 1),
                'Perimeter_um': round(perimeter, 1),
                'Elongation_Index': round(elongation, 2),
                'Mean_Fluorescence_Intensity': round(intensity, 1),
                'Nuclear_Volume_um3': round(nuclear_vol, 1),
                'Migration_Speed_um_hr': round(max(0, motility), 2),
                'Viability_Pct': round(viability, 1)
            })
            cell_counter += 1
            
    os.makedirs('sample_data', exist_ok=True)
    with open('sample_data/high_dim_cells.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'Cell_ID', 'Treatment', 'Cell_Area_um2', 'Perimeter_um', 
            'Elongation_Index', 'Mean_Fluorescence_Intensity', 
            'Nuclear_Volume_um3', 'Migration_Speed_um_hr', 'Viability_Pct'
        ])
        writer.writeheader()
        writer.writerows(data)

def generate_batch_trends():
    print("Generating batch_trends.csv...")
    batches = ['Batch_01', 'Batch_02', 'Batch_03']
    data = []
    
    for batch in batches:
        # Base values for simulation
        for hr in range(49): # 0 to 48 hours
            # Base variables
            temp = 37.0 + random.gauss(0, 0.15)
            ph = 7.2 - 0.008 * hr + random.gauss(0, 0.03)
            # Dissolved oxygen drops as biomass grows
            biomass = 0.5 + (12.0 - 0.5) / (1.0 + math.exp(-0.15 * (hr - 20))) + random.gauss(0, 0.2)
            biomass = max(0.1, biomass)
            do_pct = 100.0 - 7.5 * biomass + random.gauss(0, 1.5)
            do_pct = max(5.0, min(100.0, do_pct))
            
            # Inject simulated outliers/failures
            # Batch 1: sudden pH sensor drop/spike (hour 18)
            if batch == 'Batch_01' and hr == 18:
                ph = 5.2 # Outlier drop
            if batch == 'Batch_01' and hr == 19:
                ph = 5.4 # Recovery phase outlier
                
            # Batch 2: heat spike (hour 24-26)
            if batch == 'Batch_02' and hr in [24, 25, 26]:
                temp = 42.8 if hr == 25 else 40.5
                # Heat reduces dissolved oxygen and stunts biomass
                do_pct = do_pct * 0.5
                biomass -= 0.8
                
            # Batch 3: dissolved oxygen probe failure (spikes to 0 at hour 35)
            if batch == 'Batch_03' and hr == 35:
                do_pct = 0.0 # probe dropout
                
            data.append({
                'Time_Hours': hr,
                'Batch': batch,
                'Temperature_C': round(temp, 2),
                'pH': round(ph, 2),
                'Dissolved_Oxygen_Pct': round(do_pct, 1),
                'Biomass_gL': round(biomass, 3)
            })
            
    os.makedirs('sample_data', exist_ok=True)
    with open('sample_data/batch_trends.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'Time_Hours', 'Batch', 'Temperature_C', 'pH', 'Dissolved_Oxygen_Pct', 'Biomass_gL'
        ])
        writer.writeheader()
        writer.writerows(data)

if __name__ == '__main__':
    generate_spectroscopy()
    generate_dose_response()
    generate_high_dim_cells()
    generate_batch_trends()
    print("All sample datasets generated successfully.")
