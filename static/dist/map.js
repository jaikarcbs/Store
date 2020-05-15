function initMap() {
	var myCenter=new google.maps.LatLng(41.286011,-72.974297);
    var mapProp = {
  		center:myCenter,
  		zoom:17,
  		mapTypeId:google.maps.MapTypeId.ROADMAP
  	};
	var map=new google.maps.Map(document.getElementById("map"),mapProp);
	var marker=new google.maps.Marker({
  		position:myCenter,
  		animation:google.maps.Animation.BOUNCE
  	});
	marker.setMap(map);
}