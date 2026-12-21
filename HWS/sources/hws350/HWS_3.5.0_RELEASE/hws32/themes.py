from __future__ import annotations

class ThemeDetector:
    """Post-hoc dominant-process synthesis. Themes are outputs, never exogenous scripts."""
    process_map={
        "war":"war/security competition","peace_implementation":"peace execution/demobilization",
        "reconstruction":"reconstruction","normal_growth":"normal growth/accumulation",
        "structural_transition":"industrial-technological transition","political_crisis":"political mobilization/institutional crisis",
        "financial_crisis":"financial-fiscal stress","epidemic":"public-health shock",
    }
    def summarize(self, regime_history:list[dict], top_n:int=4):
        acc={k:0.0 for k in self.process_map}; count=0
        for snapshot in regime_history:
            for _,scores in snapshot.items():
                count+=1
                for k in acc: acc[k]+=float(scores.get(k,0.0))
        if count: acc={k:v/count for k,v in acc.items()}
        ranked=sorted(acc.items(),key=lambda kv:kv[1],reverse=True)[:top_n]
        return [{"process":self.process_map[k],"score":v,"regime_key":k} for k,v in ranked]
