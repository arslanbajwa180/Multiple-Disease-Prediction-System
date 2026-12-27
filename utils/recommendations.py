"""Basic precautions and health recommendations shown with every result (DF-08).

These are general, non-prescriptive guidance messages. Every list starts by
directing the user to a qualified healthcare professional, because the
system is a screening aid and not a diagnostic tool.
"""

RECOMMENDATIONS = {
    ("diabetes", "higher"): ("Health Recommendations", [
        "Consult a qualified healthcare professional for proper testing.",
        "Choose balanced meals and limit sugary drinks.",
        "Stay physically active according to your ability.",
        "Monitor blood glucose if advised by your doctor.",
    ]),
    ("diabetes", "lower"): ("Healthy Lifestyle Tips", [
        "Maintain a balanced and nutritious diet.",
        "Exercise regularly according to your ability.",
        "Attend routine health check-ups when appropriate.",
        "Consult a doctor if you have symptoms or concerns.",
    ]),
    ("heart", "higher"): ("Health Recommendations", [
        "Consult a doctor or cardiologist for a proper heart evaluation.",
        "Seek emergency care immediately for chest pain, severe breathlessness or fainting.",
        "Have your blood pressure and cholesterol checked as advised.",
        "Avoid smoking and limit salt, fried and fatty foods.",
        "Stay active only at a level your doctor considers safe.",
    ]),
    ("heart", "lower"): ("Healthy Lifestyle Tips", [
        "Keep a heart-healthy diet rich in vegetables, fruit and whole grains.",
        "Aim for regular physical activity.",
        "Check blood pressure and cholesterol periodically.",
        "Do not ignore chest pain or breathlessness; consult a doctor if they occur.",
    ]),
    ("liver", "higher"): ("Health Recommendations", [
        "Consult a doctor to review your liver function tests.",
        "Avoid alcohol completely until you have been assessed.",
        "Do not take painkillers, herbal or other supplements without medical advice.",
        "Ask your doctor about testing and vaccination for hepatitis.",
        "Eat a balanced diet and maintain a healthy weight.",
    ]),
    ("liver", "lower"): ("Healthy Lifestyle Tips", [
        "Limit or avoid alcohol.",
        "Maintain a healthy weight and balanced diet.",
        "Ask your doctor about hepatitis B vaccination if you are not vaccinated.",
        "Consult a doctor if you notice yellowing of the eyes or skin, or dark urine.",
    ]),
    ("anemia", "higher"): ("Health Recommendations", [
        "Consult a doctor to find the cause of anemia (iron, vitamin B12, folate or other).",
        "Do not start iron or vitamin supplements without medical advice.",
        "Include iron-rich foods such as lentils, beans, leafy greens and lean meat, with a source of vitamin C.",
        "Seek urgent care for breathlessness, chest pain or fainting.",
    ]),
    ("anemia", "lower"): ("Healthy Lifestyle Tips", [
        "Maintain a balanced diet with iron-rich foods.",
        "Repeat a blood count when advised by your doctor.",
        "Consult a doctor if tiredness, dizziness or paleness persists.",
    ]),
    ("pneumonia", "higher"): ("Health Recommendations", [
        "Consult a doctor promptly for a clinical examination.",
        "Seek emergency care for difficulty breathing, bluish lips, confusion or very high fever.",
        "Rest and drink plenty of fluids.",
        "Do not take antibiotics unless they are prescribed for you.",
    ]),
    ("pneumonia", "lower"): ("Healthy Lifestyle Tips", [
        "An AI image check can miss disease; consult a doctor if cough or fever persists.",
        "Ask your doctor about flu and pneumococcal vaccination.",
        "Avoid smoking and second-hand smoke.",
    ]),
}

HIGHER_RISK = {"diabetes": 1, "heart": 1, "liver": 1, "anemia": "Anemic", "pneumonia": "PNEUMONIA"}


def get_recommendations(module, prediction):
    """Return (title, [items]) for a module's prediction."""
    level = "higher" if prediction == HIGHER_RISK[module] else "lower"
    return RECOMMENDATIONS[(module, level)]
