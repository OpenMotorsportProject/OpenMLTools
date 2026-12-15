use openmltools::catalog::tools;
use std::collections::HashMap;

#[test]
fn every_tool_matches_python_on_three_distinct_inputs() {
    let catalog = tools();
    let mut rows = HashMap::new();
    for line in include_str!("expected.tsv").lines() {
        let fields: Vec<_> = line.split('\t').collect();
        let id = fields[0];
        let tool = catalog.iter().find(|t| t.id == id).unwrap();
        let input = std::array::from_fn(|i| fields[i + 1].parse::<i32>().unwrap());
        let values = tool.values(input);
        assert_eq!(values.len(), fields.len() - 5, "{id}");
        for (computed, raw) in values.iter().zip(&fields[5..]) {
            let want = raw.parse::<f64>().unwrap();
            assert!(
                (computed - want).abs() <= 1e-11 * want.abs().max(1.0),
                "{id} {input:?}: {computed} vs {want}"
            );
        }
        let seen = rows.entry(id).or_insert_with(Vec::new);
        assert!(!seen.contains(&input));
        seen.push(input);
    }
    assert_eq!(catalog.len(), rows.len());
    for t in catalog {
        assert_eq!(rows[t.id.as_str()].len(), 3);
    }
}
