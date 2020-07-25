module.exports = function(grunt) {
    grunt.initConfig({
        pkg: grunt.file.readJSON('package.json'),
        concat: {
            css: {
                src: [
                    'static_ck360/css/all.css',
                    'static_ck360/dist/font-awesome.min.css',
                    'static_ck360/dist/dPagination.css',
                    'static_ck360/dist/bootstrap.min.css',
                    'static_ck360/dist/ionicons.min.css',
                    'static_ck360/dist/jquery-ui.min.css',
                    'static_ck360/dist/rateit.css',
                    'static_ck360/dist/jquery.loader.min.css',
                    'static_ck360/dist/dataTables.bootstrap4.min.css',
                    'static_ck360/dist/yamm.css',
                    'static_ck360/dist/slick.css',
                    'static_ck360/dist/slick-theme.css',
                    'static_ck360/dist/easy-autocomplete.css',
                    'static_ck360/dist/easy-autocomplete.themes.css',
                    'static_ck360/dist/select2.css',
                    'static_ck360/dist/select2.min.css',
                    'static_ck360/toastr/css/jquery.toastmessage.css',
                    'static_ck360/datetimepicker/css/bootstrap-datetimepicker.min.css',
                  
                ],
    
    
                    dest: 'static_ck360/dist/vendor.min.css'
            },
            js: {
                options: {
                    separator: ';'
                },
                src: [
                    'static_ck360/dist/jquery.min.js',
                    'static_ck360/dist/jquery-migrate-3.0.0.min.js',
                    'static_ck360/dist/popper.min.js',
                    'static_ck360/dist/jquery-ui.min.js',
                    'static_ck360/dist/ie10-viewport-bug-workaround.js',
                    'static_ck360/dist/jquery.dataTables.min.js',
                    'static_ck360/dist/slick.min.js',
                    'static_ck360/dist/jquery.rateit.min.js',
                    'static_ck360/dist/jquery.form.min.js',
                    'static_ck360/dist/jquery.loader.min.js',
                    'static_ck360/dist/jquery.easy-autocomplete.js',
                    'static_ck360/dist/jquery.easy-autocomplete.min.js',
                    'static_ck360/dist/loadingoverlay.min.js',
                    'static_ck360/dist/jquery.dPagination.js',
                    'static_ck360/dist/jquery.toastmessage.js',
                    'static_ck360/dist/jquery.imgzoom.js',
                    'static_ck360/dist/jquery.iframe-transport.js',
                    'static_ck360/dist/jquery.fileupload.js',
                    'static_ck360/dist/jquery.cookie.js',
                    'static_ck360/datetimepicker/js/bootstrap-datetimepicker.js',
                    'static_ck360/dist/dataTables.bootstrap4.min.js',
                    'static_ck360/dist/dataTables.select.min.js',
                    'static_ck360/dist/bootstrap.min.js',
                ],
                dest: 'static_ck360/dist/vendor.min.js'
            }
        },
    });
    // grunt.loadNpmTasks('grunt-contrib-uglify');
    // grunt.loadNpmTasks('grunt-contrib-jshint');
    // grunt.loadNpmTasks('grunt-contrib-qunit');
    // grunt.loadNpmTasks('grunt-contrib-watch');
    grunt.loadNpmTasks('grunt-contrib-concat');
    grunt.registerTask('default', ['concat']);
};


