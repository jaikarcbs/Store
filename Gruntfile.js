module.exports = function(grunt) {
    grunt.initConfig({
        pkg: grunt.file.readJSON('package.json'),
        concat: {
            css: {
                src: [
                    'static_wyorg/dist/dPagination.css',
                    'static_wyorg/dist/bootstrap.min.css',
                    'static_wyorg/dist/jquery.loader.min.css',
                    'static_wyorg/bs4_datatables/datatables.min.css',
                    'static_wyorg/dist/yamm.css',
                    'static_wyorg/dist/slick.css',
                    'static_wyorg/dist/slick-theme.css',
                    'static_wyorg/dist/easy-autocomplete.css',
                    'static_wyorg/dist/easy-autocomplete.themes.css',

                  
                ],
    
    
                    dest: 'static_wyorg/dist/vendor.min.css'
            },
            js: {
                options: {
                    separator: ';'
                },
                src: [
                    'static_wyorg/dist/jquery.min.js',
                    // 'static_wyorg/dist/jquery-migrate-3.0.0.min.js',
                    'static_wyorg/dist/popper.min.js',
                    // 'static_wyorg/dist/jquery.dataTables.min.js',
                    'static_wyorg/dist/slick.min.js',
                    'static_wyorg/dist/jquery.form.min.js',
                    'static_wyorg/dist/jquery.loader.min.js',
                    'static_wyorg/dist/jquery.easy-autocomplete.js',
                    'static_wyorg/dist/jquery.easy-autocomplete.min.js',
                    'static_wyorg/dist/jquery.dPagination.js',
                    'static_wyorg/bs4_datatables/datatables.min.js',
                    // 'static_wyorg/dist/dataTables.select.min.js',
                    'static_wyorg/dist/bootstrap.min.js',
                ],
                dest: 'static_wyorg/dist/vendor.min.js'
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


