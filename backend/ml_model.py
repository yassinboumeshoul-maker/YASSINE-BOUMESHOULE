import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, timedelta

class ShelfLifePredictor:
    def __init__(self):
        # In a real scenario, this would load a trained model from joblib
        # Here we mock the ComBase training logic with a deterministic basic model
        self._initialize_mock_model()
        
    def _initialize_mock_model(self):
        """Simulates training on ComBase data."""
        # Baseline shelf life at 4C for different products (in days)
        self.baselines = {
            'lait_uht': 90,
            'lait_pasteurise': 5,
            'jus': 30,
            'yaourt': 30,
            'viande': 5,
            'fromage': 45,
            'conserve': 730,
            'autre': 10
        }
        
    def calculate_arrhenius_q10(self, temp, baseline_temp=4.0, q10=2.5):
        """
        Calculates degradation acceleration factor using Q10.
        Typical Q10 for food spoilage is around 2-3.
        """
        delta_t = temp - baseline_temp
        acceleration_factor = q10 ** (delta_t / 10.0)
        return acceleration_factor

    def apply_microbiological_adjustment(self, data, remaining_days):
        """Adjusts prediction based on specific parameters like pH, aw, and handling."""
        penalty = 0.0
        
        # Open product penalty
        if data.get('produit_ouvert', 'non') == 'oui':
            penalty += 0.5 # 50% reduction in shelf life if opened
            
        # Cold chain break
        if data.get('rupture_froid', 'non') == 'oui':
            penalty += 0.3
            
        # Preservatives
        if data.get('conservateurs', 'non') == 'oui':
            penalty -= 0.2 # 20% extension
            
        # Humidity adjustments
        hum_str = data.get('humidite')
        try:
            if hum_str is not None:
                humidite = float(hum_str)
                if humidite > 85.0:
                    penalty += 0.15 # High humidity accelerates spoilage
                elif humidite < 40.0:
                    penalty -= 0.1 # Low humidity preserves better
        except ValueError:
            pass
            
        # pH adjustments - simplified
        ph_str = data.get('ph')
        ph = float(ph_str) if ph_str else 7.0
        
        if ph < 4.5:
            penalty -= 0.1 # Acidic environments slow growth
            
        # Cap penalty
        penalty = max(-0.5, min(0.9, penalty))
        
        return remaining_days * (1.0 - penalty)

    def predict(self, data):
        """
        Main prediction function combining Arrhenius/Q10 and microbial adjustments.
        """
        product_type = data.get('produit', 'autre')
        temp = float(data.get('temperature', 4.0))
        
        # 1. Get Baseline
        baseline_days = self.baselines.get(product_type, self.baselines['autre'])
        
        # 2. Apply Arrhenius/Q10 Temperature effect
        acc_factor = self.calculate_arrhenius_q10(temp)
        temp_adjusted_days = baseline_days / max(0.1, acc_factor)
        
        # 3. Apply Microbiological & Handling Adjustments
        final_days = self.apply_microbiological_adjustment(data, temp_adjusted_days)
        
        # Saftey Checks & Formatting
        final_days = max(0, int(round(final_days)))
        
        # Calculate Dates
        prod_date_str = data.get('date_production')
        if not prod_date_str:
            raise ValueError("Date de production est requise.")
            
        prod_date = datetime.strptime(prod_date_str, "%Y-%m-%d")
        estimated_date = prod_date + timedelta(days=final_days)
        
        # Determine Risk Level
        risk = "Vert"
        confidence = 92
        
        if final_days < 2:
            risk = "Rouge"
            confidence = 85
        elif final_days < 5:
            risk = "Orange"
            confidence = 88
            
        # Scientific explanation
        explanation = f"Basé sur le modèle d'Arrhenius avec Q10=2.5. La température de {temp}°C accélère la dégradation par un facteur de {acc_factor:.2f}. "
        if data.get('rupture_froid') == 'oui':
            explanation += "La rupture de la chaîne du froid a considérablement réduit la durée de conservation. "
        
        return {
            "duree_restante_jours": final_days,
            "nouvelle_date_estimee": estimated_date.strftime("%Y-%m-%d"),
            "niveau_risque": risk,
            "pourcentage_confiance": confidence,
            "explication_scientifique": explanation,
            "chart_data": self._generate_growth_curve(final_days)
        }
        
    def _generate_growth_curve(self, total_days):
        """Generates mock microbial growth data for Chart.js"""
        days = list(range(max(5, total_days + 3)))
        # Exponential growth curve simplified
        growth = [ (1.2 ** d) for d in days ]
        return {"labels": days, "data": growth}
