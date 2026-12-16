async function filterClothes() {
    
    const type = document.getElementById("filterType").value;
    const color = document.getElementById("filterColor").value;
    const season = document.getElementById("filterSeason").value;
    const occasion = document.getElementById("filterOccasion").value;

    const params = new URLSearchParams({
        type: type,
        color: color,
        season: season,
        occasion: occasion
    });

    await loadClothes(`/filter_clothes?${params.toString()}`);
}


function resetFilters() {

    document.getElementById("filterType").value = "";
    document.getElementById("filterColor").value = "";
    document.getElementById("filterSeason").value = "";
    document.getElementById("filterOccasion").value = "";

    loadClothes();
}1