// JavaScript

function get_class(name) {
    var clazz;
    try {
        // Java8 Nashorn
        clazz = eval("Java.type(name).class");
    } catch (e) {
        // Java7 Rhino
        clazz = eval("Packages." + name);
    }

    return clazz;
}

function logDoc(doc) {
    if (logger.isTraceEnabled()) {
        var fieldNames = doc.getFieldNames()
        var jDoc = {};
        for (var namesIter = fieldNames.iterator(); namesIter.hasNext();) {
            var fieldName = namesIter.next();
            jDoc[fieldName] = []
            var fieldValues = doc.getFieldValues(fieldName)
            for (var valIter = fieldValues.iterator(); valIter.hasNext();) {
                fieldValue = valIter.next();
                jDoc[fieldName].push(String(fieldValue.toString()))
            }
        }
        logger.trace("NEWDOC: " + JSON.stringify(jDoc));
    }
}

function processAdd(cmd) {

    doc = cmd.solrDoc;  // org.apache.solr.common.SolrInputDocument
    logDoc(doc);
    id = doc.getFieldValue("id");
    logger.info("update-script#processAdd: id=" + id);

    // Set a field value:
    //  doc.setField("foo_s", "whatever");

    // Get a configuration parameter:
    //  config_param = params.get('config_param');  // "params" only exists if processor configured with <lst name="params">

    // Get a request parameter:
    // some_param = req.getParams().get("some_param")

    // Add a field of field names that match a pattern:
    //   - Potentially useful to determine the fields/attributes represented in a result set, via faceting on field_name_ss
    //  field_names = doc.getFieldNames().toArray();
    //  for(i=0; i < field_names.length; i++) {
    //    field_name = field_names[i];
    //    if (/attr_.*/.test(field_name)) { doc.addField("attribute_ss", field_names[i]); }
    //  }

    // The idea here is to use the file's content_type value to
    // simplify into user-friendly values, such that types of, say, image/jpeg and image/tiff
    // are in an "Images" facet

    // var ct = doc.getFieldValue("content_type");
    // if (ct) {
    //     // strip off semicolon onward
    //     var semicolon_index = ct.indexOf(';');
    //     if (semicolon_index != -1) {
    //         ct = ct.substring(0, semicolon_index);
    //     }
    //     // and split type/subtype
    //     var ct_type = ct.substring(0, ct.indexOf('/'));
    //     var ct_subtype = ct.substring(ct.indexOf('/') + 1);
    //
    //     var doc_type;
    //     switch (true) {
    //         case /^application\/rtf/.test(ct) || /wordprocessing/.test(ct):
    //             doc_type = "doc";
    //             break;
    //
    //         case /html/.test(ct):
    //             doc_type = "html";
    //             break;
    //
    //         case /^image\/.*/.test(ct):
    //             doc_type = "image";
    //             break;
    //
    //         case /presentation|powerpoint/.test(ct):
    //             doc_type = "presentation";
    //             break;
    //
    //         case /spreadsheet|excel/.test(ct):
    //             doc_type = "spreadsheet";
    //             break;
    //
    //         case /^application\/pdf/.test(ct):
    //             doc_type = "pdf";
    //             break;
    //
    //         case /^text\/plain/.test(ct):
    //             doc_type = "text"
    //             break;
    //
    //         default:
    //             break;
    //     }
    //
    //     // TODO: error handling needed?   What if there is no slash?
    //     if (doc_type) {
    //         doc.setField("doc_type", doc_type);
    //     }
    //     doc.setField("content_type_type_s", ct_type);
    //     doc.setField("content_type_subtype_s", ct_subtype);
    // }
    //
    // var content = doc.getFieldValue("content");
    // if (!content) {
    //     return; //No content found, so we are done here
    // }
    //
    // var analyzer =
    //     req.getCore().getLatestSchema()
    //         .getFieldTypeByName("text_email_url")
    //         .getIndexAnalyzer();
    //
    // var token_stream =
    //     analyzer.tokenStream("content", content);
    // var term_att = token_stream.getAttribute(get_class("org.apache.lucene.analysis.tokenattributes.CharTermAttribute"));
    // var type_att = token_stream.getAttribute(get_class("org.apache.lucene.analysis.tokenattributes.TypeAttribute"));
    // token_stream.reset();
    // while (token_stream.incrementToken()) {
    //     doc.addField(type_att.type().replace(/\<|\>/g, '').toLowerCase() + "_ss", term_att.toString());
    // }
    // token_stream.end();
    // token_stream.close();

}

function processDelete(cmd) {
    // no-op
}

function processMergeIndexes(cmd) {
    // no-op
}

function processCommit(cmd) {
    // no-op
}

function processRollback(cmd) {
    // no-op
}

function finish() {
    // no-op
}
