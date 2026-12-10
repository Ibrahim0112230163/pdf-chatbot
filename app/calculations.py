"""Auditable calculations over retrieved book models. Never eval user/LLM code."""
import math
import re
from decimal import Decimal

NUMBER = r"([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)(?!\d|\.\d|[eE][+-]?\d)"


def calculation(question: str, hits: list[dict]):
    q = question.lower().replace("²", "2").replace("−", "-").replace(",", "")
    if any(abs(Decimal(m[1]))>Decimal('1e12') for m in re.finditer(NUMBER,q)):
        return "I don't know: a numerical input exceeds the supported calculation range.",[]
    formulas = {h.get("formula_id"): h for h in hits if h["type"] == "formula"}

    def result(answer, source):
        return answer, [source]

    if any(word in q for word in ("house", "house-price")) and any(word in q for word in ("price", "predict", "worth")):
        source = formulas.get("house_price")
        area = re.search(NUMBER+r"\s*(?:m2|square met(?:re|er)s?)",q)
        age = re.search(NUMBER+r"\s*years?",q) or re.search(r"aged?\s*"+NUMBER,q)
        if source and area and age:
            a,y = Decimal(area[1]),Decimal(age[1])
            if a <= 0 or y < 0 or a > 10000000 or y > 10000:
                return result("I don't know: the supplied area or age is outside the supported calculation range.",None)
            c = {k:Decimal(str(v)) for k,v in source["constants"].items()}
            thousands = c["intercept"]+c["area_weight"]*a+c["age_weight"]*y
            dollars = thousands*c["dollars_per_unit"]
            return result(f"Using the book's model: {c['intercept']} + {c['area_weight']} × {a} − {abs(c['age_weight'])} × {y} = {thousands} thousand dollars = ${dollars:,.2f}.",source)

    if "sigmoid" in q and (match := re.search(r"(?:z\s*(?:=|is)|score\s*(?:of|=|is)?)\s*"+NUMBER,q)):
        if source := formulas.get("sigmoid"):
            z = float(match[1])
            value = 1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))
            return result(f"sigmoid({z:g}) = 1 / (1 + exp(−({z:g}))) = {value:.6f} ({value*100:.2f}%).",source)

    if any(w in q for w in ("medical test", "disease", "prevalence")) and any(w in q for w in ("positive", "posterior", "bayes")):
        source = formulas.get("bayes")
        if source:
            c = source["constants"]
            prevalence = re.search(NUMBER+r"\s*(?:%|percent)\s*(?:prevalence|of (?:people|the population))",q)
            prevalence = prevalence or re.search(r"(?:prevalence\s*(?:is|=|of)?|affects)\s*"+NUMBER+r"\s*(?:%|percent)",q)
            sensitivity = re.search(r"sensitivity\s*(?:is|=|of)?\s*"+NUMBER+r"\s*(?:%|percent)",q) or re.search(NUMBER+r"\s*(?:%|percent)\s*sensitivity",q)
            fpr = re.search(r"false.positive rate\s*(?:is|=|of)?\s*"+NUMBER+r"\s*(?:%|percent)",q) or re.search(NUMBER+r"\s*(?:%|percent)\s*false.positive rate",q)
            matched_rates = [m.span() for m in (prevalence,sensitivity,fpr) if m]
            if any(not any(a<=m.start() and m.end()<=b for a,b in matched_rates) for m in re.finditer(NUMBER+r"\s*(?:%|percent)",q)):
                return None  # Let the model clarify an unrecognised percentage instead of ignoring it.
            p = float(prevalence[1])/100 if prevalence else c["prevalence"]
            s = float(sensitivity[1])/100 if sensitivity else c["sensitivity"]
            f = float(fpr[1])/100 if fpr else c["false_positive_rate"]
            if not all(0 <= v <= 1 for v in (p,s,f)) or s*p+f*(1-p)==0:
                return result("I don't know: those rates are invalid or the probability of a positive result is zero.",None)
            value = s*p/(s*p+f*(1-p))
            return result(f"Using prevalence {p:g}, sensitivity {s:g} and false positive rate {f:g}: P(disease | positive) = ({s:g} × {p:g}) / ({s:g} × {p:g} + {f:g} × (1 − {p:g})) = {value:.6f}, or {100*value:.2f}%.",source)

    if "gradient" in q and ("new weight" in q or "update" in q):
        if source := formulas.get("gradient"):
            w = re.search(r"(?:old )?weight\s*(?:=|is|of)?\s*"+NUMBER,q)
            lr = re.search(r"learning rate\s*(?:=|is|of)?\s*"+NUMBER,q)
            g = re.search(r"gradient\s*(?:=|is|of)?\s*"+NUMBER,q)
            if w and lr and g:
                w,lr,g = (Decimal(m[1]) for m in (w,lr,g))
                if lr <= 0:
                    return result("I don't know: the learning rate must be positive for this calculation.",None)
                return result(f"New weight = {w} − {lr} × ({g}) = {w-lr*g}.",source)

    if "fraud" in q and ("precision" in q or "recall" in q):
        if source := formulas.get("metrics"):
            flagged = re.search(r"flags?\s*"+NUMBER,q)
            tp = re.search(NUMBER+r"\s*(?:of (?:them|these)|truly|true positives)",q)
            if flagged and tp:
                flagged,tp = float(flagged[1]),float(tp[1])
                positive = source["constants"]["positive"]
                explicit_total = re.search(NUMBER+r"\s*(?:total fraudulent|frauds? in total)",q)
                if explicit_total:
                    positive = float(explicit_total[1])
                if not 0 <= tp <= min(flagged,positive) or flagged <= 0 or positive <= 0 or not all(float(v).is_integer() for v in (flagged,tp,positive)):
                    return result("I don't know: the supplied counts do not define valid precision and recall.",None)
                return result(f"Using {positive:g} total fraudulent cases from the book's example: precision = {tp:g}/{flagged:g} = {100*tp/flagged:.2f}%; recall = {tp:g}/{positive:g} = {100*tp/positive:.2f}%.",source)

    if "loan" in q and any(w in q for w in ("approve", "reject", "decision")):
        source = next((h for h in hits if h["label"] == "Figure 7.1.1"),None)
        if source:
            high = None
            if re.search(r"income\s+(?:not above|below|at most)\s+40k",q):
                high = False
            elif re.search(r"income\s+above\s+40k",q):
                high = True
            elif income := re.search(r"income\s*(?:of|is|=)?\s*\$?"+NUMBER+r"\s*(k)?",q):
                high = float(income[1]) * (1000 if income[2] else 1) > 40000
            if high is True:
                debt = re.search(r"debt ratio\s*(?:of|is|=)?\s*"+NUMBER,q)
                if debt:
                    value = float(debt[1])
                    decision = "Reject" if value > .45 else "Approve"
                    return result(f"{decision}. Income above 40k → debt ratio above 0.45? {'Yes' if value>.45 else 'No'} ({value:g}) → {decision}.",source)
            elif high is False:
                if "no guarantor" in q or "without a guarantor" in q:
                    return result("Reject. Income is not above 40k → has guarantor? No → Reject.",source)
                if "has a guarantor" in q or "with a guarantor" in q or "has guarantor" in q:
                    return result("Approve. Income is not above 40k → has guarantor? Yes → Approve.",source)
            return result("I don't know: following the loan tree requires income and either debt ratio (income above 40k) or guarantor status.",None)
    return None

