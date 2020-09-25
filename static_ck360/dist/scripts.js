let deviceAgent = navigator.userAgent.toLowerCase();

let getBrowserWidth = function () {
    if (window.innerWidth < 768) {
        // Extra Small Device
        return "xs";
    } else if (window.innerWidth < 991) {
        // Small Device
        return "sm"
    } else if (window.innerWidth < 1199) {
        // Medium Device
        return "md"
    } else {
        // Large Device
        return "lg"
    }
};
if (!sessionStorage.getItem("appDownload")) {
    let device = getBrowserWidth();
    if (device === "xs" || (device === "sm" && deviceAgent.match(/android/i))) {
        if (deviceAgent.match(/android/i)) {
            // Application notification in mobile browsers
            // appDownloadShow();
        } else if (!(deviceAgent.match(/iphone|ipod|ipad/i) || deviceAgent.match(/iemobile/i) || deviceAgent.match(/iphone/i) || deviceAgent.match(/ipad/i) || deviceAgent.match(/ipod/i))) {
            // appDownloadShow();
        }
    } else {
        // appDownloadHide();
    }
}
$('.app-download-closeBtn').on('click', function () {
    if ($(".navbar-top-main").find('.app-download-banner')) {
        $(".navbar-top-main").find('.app-download-banner').remove();
        $('.submenu_container').css({
            'padding-top': '80px'
        });
    }
    sessionStorage.setItem('appDownload', 'closed');
});

function appDownloadShow() {
    $(".navbar-top-main").prepend("<div class='app-download-banner visible-sm visible-xs'><span><a class='app-download-closeBtn'>✕</a></span> <div class='app-logo-icon'></div><div class='app-content'><span class='appHeadeing'>example-store</span><span class='app-rating'><i class='fa fa-star'></i><i class='fa fa-star'></i><i class='fa fa-star'></i><i class='fa fa-star'></i><i class='fa fa-star'></i><span> 5/5</span></span><p>Try Our App For Better Experience </p></div><a href='https://play.google.com/store/apps/details?id=com.example-store.deal' target='_blank' rel='noopener noreferrer' title='INSTALL' class='d-button d-button-primary app-install-btn d-button-inner'>INSTALL</a></div>");
    $('.submenu_container').css({
        'padding-top': '130px'
    });
}

function appDownloadHide() {
    if ($(".navbar-top-main").find('.app-download-banner')) {
        $(".navbar-top-main").find('.app-download-banner').remove();
        $('.submenu_container').css({
            'padding-top': '80px'
        });
    }
}


function prepareDocument() {
    // using $
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie != '') {
            let cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                let cookie = $.trim(cookies[i]);
                // Does this cookie string begin with the name we want?
                if (cookie.substring(0, name.length + 1) == (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    let csrftoken = getCookie('csrftoken');

    // console.log(csrftoken);

    function csrfSafeMethod(method) {
        // these HTTP methods do not require CSRF protection
        return (/^(GET|HEAD|OPTIONS|TRACE)$/.test(method));
    }

    $.ajaxSetup({
        beforeSend: function (xhr, settings) {
            if (!csrfSafeMethod(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", csrftoken);
            }
        }
    });


    // // Javascript to enable link to tab ******************
    // let hash = document.location.hash;
    // let prefix = "tab_";

    // if (hash) {
    //     hash = hash.replace(prefix,'');
    //     let hashPieces = hash.split('?');
    //     activeTab = $('.nav-tabs a[href=' + hashPieces[0] + ']');
    //     activeTab && activeTab.tab('show');
    // }

    // // Change hash for page-reload
    // $('.nav-tabs a').on('shown', function (e) {
    //     window.location.hash = e.target.hash.replace("#", "#" + prefix);
    // });

    // // **************************************************

    //code to prepare page here.
    // $.ajaxSetup({
    //   data: {csrfmiddlewaretoken: '{{ csrf_token }}' },
    // });

    $("form#search").submit(function () {
        text = $("#id_q").val();
        if (text == "" || text == "Search") {
            // if empty, pop up alert
            alert("Enter a search term.");
            // halt submission of form
            return false;
        }
    });

    // $("#submit_review").click( function (e) {
    //     e.preventDefault();
    //     // body...
    //     addProductReview();
    // });

    // $("#review_form").hide();
    // $("#add_review").show();

    // $("#add_review").click(function() {
    //     $("#review_form").show();
    //     $("#add_review").hide();

    // });

    // $("#button-id-cancel_review").click(function() {

    //     $("#review_form").hide();
    //     $("#add_review").show();

    // });

    // $(".addtocart").click(function() {

    //     let product_slug = $(this).data("productslug");
    //     let vendor_id = $(this).data("vendorid");
    //     let quantity = $(this).data("quantity");

    //     addToCart(product_slug, parseInt(vendor_id, 10), parseInt(quantity, 10));

    // });


    // $("#id_city").bind("change", function() {
    //     getPreferredVendors($(this).val());
    // });

    $(".removefromcart").click(function () {

        let product_slug = $(this).data("productslug");
        let vendor_id = $(this).data("vendorid");

        removeFromCart(product_slug, parseInt(vendor_id, 10));

    });


    $(".addtocart2").click(function () {

        let product_slug = $(this).data("productslug");
        let vendor_id = $(this).data("vendorid");
        // let quantity =$(this).data("quantity");
        // alert("#id" + vendor_id + "-" + product_slug + "_quantity");
        let quantity = $("#id_" + vendor_id + "-" + product_slug + "-quantity").val();

        // alert(quantity);
        // validate
        // vendor id and qty
        addToCart(product_slug, parseInt(vendor_id, 10), parseInt(quantity, 10));

    });

    $(".addtowishlist").click(function () {

        let product_slug = $(this).data("productslug");
        let vendor_id = $(this).data("vendorid");
        // let quantity =$(this).data("quantity");
        // let quantity=$("#id_quantity").val();

        // validate
        // vendor id and qty
        addToWishlist(product_slug, parseInt(vendor_id, 10));

    });

    // $('.danger').popover({
    //     html: true,
    //     content: function() {
    //         return $('#popover_content_wrapper').html();
    //     }
    // });


    // $('input[name="shipping_charges-delivery_option"]:radio').change(function() {

    //     $.post("/checkout/get_shipping_charges/", { 'delivery_option': $(this).val() }, function(response) {

    //         $('#id_shipping_charges-shipping_charges').val(response.shipping_charges);
    //             // console.log(response);
    //     });

    // });

    // $('input[name="paytype-payment_method"]:radio').change(function() {

    //     let payment_method = $(this).val();
    //     let shipping_state = $('#id_paytype-shipping_state').val();
    //     let delivery_option = $('#id_paytype-delivery_option').val();

    //     let avail_credit = false;
    //     if ($('#id_paytype-avail_credit').is(":checked")) {
    //         avail_credit = true;
    //     }

    //     // if (payment_method === "cod") {
    //     let params = {
    //         'delivery_option': delivery_option,
    //         'shipping_state': shipping_state,
    //         'avail_credit': avail_credit,
    //         'payment_method': payment_method,
    //     };
    //     $.post("/checkout/get_cash_on_delivery_charges/", params, function(response) {
    //         $('#id_paytype-total').val(response.total)
    //         $('#id_paytype-total_cash_on_delivery_charges').val(response.cash_on_delivery_charges)
    //         $('#id_paytype-availed_credit_amount').val(response.availed_credit_amount);
    //         $('#id_paytype-balance_payable_by_payment_method').val(response.balance_payable_by_payment_method);
    //     });

    // });

    // $('#id_paytype-avail_credit').change(function() {
    //     console.log(avail_credit);
    //     let avail_credit = false;
    //     if ($(this).is(":checked")) {
    //         avail_credit = true;
    //     }

    //     let shipping_state = $('#id_paytype-shipping_state').val();
    //     let delivery_option = $('#id_paytype-delivery_option').val();
    //     let payment_method = $('input[name="paytype-payment_method"]:checked').val();

    //     let params = {
    //         'delivery_option': delivery_option,
    //         'shipping_state': shipping_state,
    //         'avail_credit': avail_credit,
    //         'payment_method': payment_method,
    //     };
    //     $.post("/checkout/get_cash_on_delivery_charges/", params, function(response) {
    //         $('#id_paytype-total').val(response.total)
    //         $('#id_paytype-total_cash_on_delivery_charges').val(response.cash_on_delivery_charges)

    //         $('#id_paytype-availed_credit_amount').val(response.availed_credit_amount);
    //         $('#id_paytype-balance_payable_by_payment_method').val(response.balance_payable_by_payment_method);
    //         console.log(response);
    //     });
    // });


    $(".show_category").click(function show_category() {
        let form = document.getElementById('facetednav_form');

        let category_slug = $(this).data("categoryslug");
        let vendor_slug = $(this).data("vendorslug");

        let elements = document.getElementsByName("current_category_slug");
        if (elements && elements.length > 0) {
            elements[0].value = category_slug;
        }

        // form.method="GET"
        form.submit();
    });

    $(".search_product").click(function search_product() {
        let form = document.getElementById('facetednav_form');

        let q = document.getElementById('id_q');

        let elements = document.getElementsByName("search_key_word");
        if (elements && elements.length > 0) {
            elements[0].value = q.value;
        }
        hiddenField = document.createElement("input");
        hiddenField.setAttribute("type", "hidden");
        hiddenField.setAttribute("name", "new_search_request");
        hiddenField.setAttribute("value", "yes");

        form.appendChild(hiddenField);

        form.submit();
    });


}


function showImage(imgPath) {
    let curImage = document.getElementById('main_image');
    curImage.src = imgPath;
}


function addMessage(text, extra_tags, fadeOutMsg) {

    let message = null;

    if (extra_tags.indexOf("alert-dismissible") > 0) {

        message = $('<li class="' + extra_tags + '"><button type="button" class="close" data-dismiss="alert" aria-label="Close"><span aria-hidden="true">&times;</span></button>' + text + '</li>').hide();
    } else {
        message = $('<li class="' + extra_tags + '">' + text + '</li>').hide();
    }

    $("#messages").append(message);
    message.fadeIn(500);

    if (fadeOutMsg) {

        setTimeout(function () {
            message.fadeOut(500, function () {
                message.remove();
            });
        }, 3000);
    }
}

function addItemToCart(item) {

    let li_tag = '<li></li>';

}


function getPreferredVendors(city_id) {

    $.post("/accounts/vendor/get/", {'city_id': city_id}, function (response) {

        $("#preferred_vendors").html(response.html);
        // $("#cart_item_count").html(response.cart_item_count);
        // $.each(response.cart_items, function(i,item) {
        //     addItemToCart(item)
        // });
    });

}

function addToCart(product_slug, vendor_id, quantity, showMessage = true) {

    let cartitem = {
        product_slug: product_slug,
        vendor_id: vendor_id,
        quantity: quantity,
    };

    $.post("/cart/product/add/", cartitem,
        function (response) {

            $.post("/cart/get/", {}, function (response) {

                $("#mycartdiv").html(response.html);
                $("a #cartCount").html(response.cart_item_count);
                // if (response.cart_item_count > 0){
                //     $("#cart_item_count").show();
                // }
                // $.each(response.cart_items, function(i,item) {
                //     addItemToCart(item)
                // });

            });

            if (showMessage) {
                $.each(response.messages, function (i, item) {
                    addMessage(item.message, item.extra_tags + " alert alert-success alert-dismissible ", true);
                });

                $("#message").empty();
                // evaluate the "success" parameter
                if (response.success === true) {
                    $("#message").append(response.html);
                } else {
                    // add the error text to the review_errors div
                    $("#message").append(response.html);
                }
            }

        },
        "json");

}

function removeFromCart(product_slug, vendor_id) {

    let cartitem = {
        product_slug: product_slug,
        vendor_id: vendor_id,
    };

    $.post("/cart/product/remove/", cartitem,
        function (response) {

            $.post("/cart/get/", {}, function (response) {

                $("#mycartdiv").html(response.html);
                $("#cart_item_count").html(response.cart_item_count);
                // $.each(response.cart_items, function(i,item) {
                //     addItemToCart(item)
                // });
            });

            $.each(response.messages, function (i, item) {
                addMessage(item.message, item.extra_tags + " alert alert-success alert-dismissible ", true);
            });

            $("#message").empty();
            // evaluate the "success" parameter
            if (response.success === true) {
                $("#message").append(response.html);
            } else {
                // add the error text to the review_errors div
                $("#message").append(response.html);
            }

        },
        "json");

}


function addToWishlist(product_slug, vendor_id) {
    // alert('product added to favourite')
    let wishlist_item = {
        product_slug: product_slug,
        vendor_id: vendor_id,
        // quantity: quantity ,
    };

    // $.post("/wishlist/product/add/", wishlist_item,
    //     function(response) {

    //         // $.post("/cart/get/", {}, function(response) {

    //         //     $("#mycartdiv").html(response.html);
    //         //     $("#cart_item_count").html(response.cart_item_count);
    //         //     // $.each(response.cart_items, function(i,item) {
    //         //     //     addItemToCart(item)
    //         //     // });
    //         // });

    //         $.each(response.messages, function(i, item) {
    //             addMessage(item.message, item.extra_tags + " alert alert-success ", true);
    //         });

    //         $("#message").empty();
    //         // evaluate the "success" parameter
    //         if (response.success === true) {
    //             $("#message").append(response.html);
    //         } else {
    //             // add the error text to the review_errors div
    //             $("#message").append(response.html);
    //         }

    //     },
    //     "json");


    let jqxhr = $.post("/wishlist/product/add/", wishlist_item, function (resp) {
        // alert( "success" );
    })
        .done(function (resp) {
            // alert( "second success" );
            let response = JSON.parse(resp);
            // wishlist_count
            console.log(response,'saas')
            // jQuery.post("/wishlist/get/", {}, function(response) {
            //     console.log(response)
            //     console.log(response.wishlist_item_count,'before')
            //     let response = JSON.parse(response);
            //     console.log(response.wishlist_item_count)
          // });
            $("a #wishlist_count").html(response.wishlist_item_count);
            $.each(response.messages, function (i, item) {
                addMessage(item.message, item.extra_tags + " alert alert-success ", true);
            });
        })
        .fail(function (resp) {
            let response = JSON.parse(resp.responseText);
            for (let k in response.errors) {
                //addMessage(response.errors[k],  " alert alert-danger ", true);
            }
            $('#login').trigger('click');
            // $.each(response.errors, function(i, item) {
            //     addMessage(item.message, item.extra_tags + " alert alert-danger ", true);
            // });

            // alert( "error" );
        })
        .always(function () {
            // alert( "finished" );
        });

}


// function addProductReview() {

//     // build an object of review data to submit
//     let review = {
//         title: $("#id_title").val(),
//         content: $("#id_content").val(),
//         rating: $("#id_rating").val(),
//         slug: $("#id_slug").val(),
//         vendor_slug: $("#id_vendor_slug").val()
//     };
//     // make request, process response
//     $.post("/review/product/add/", review,
//         function(response) {
//             $("#review_errors").empty();
//             // evaluate the "success" parameter
//             if (response.success == "True") {
//                 // disable the submit button to prevent duplicates
//                 $("#submit_review").attr('disabled', 'disabled');
//                 // if this is first review, get rid of "no reviews" text
//                 $("#no_reviews").empty();
//                 // add the new review to the reviews section
//                 $("#reviews").prepend(response.html).slideDown();
//                 // get the newly added review and style it with color
//                 new_review = $("#reviews").children(":first");
//                 new_review.addClass('new_review');
//                 // hide the review form
//                 $("#review_form").hide();
//             } else {
//                 // add the error text to the review_errors div
//                 $("#review_errors").append(response.html);
//             }
//         }, "json");
// }


//     $(document).ready(function(){

//       if(window.location.hash != "") {
//           $('a[href="' + window.location.hash + '"]').click()
//       }

// });

$(function () {
    // body...
    prepareDocument();

});

$.fn.center = function () {
    this.css("position", "absolute");
    var top = ($(window).height() - $(this).outerHeight()) / 2;
    var left = ($(window).width() - $(this).outerWidth()) / 2;
    $(this).css({
        margin: 0,
        top: (top > 0 ? top : 0) + 'px',
        left: (left > 0 ? left : 0) + 'px'
    });
    this.css("visibility", "visible");
    this.css("display", "block");

    return this;
};

$(window).resize(function () {
    $('.d-popover.d-popover-modal').center();
});


